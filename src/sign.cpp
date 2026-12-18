#include "sign.hpp"
#include <chrono>
#include <memory>
#include <openssl/pem.h>
#include <openssl/rsa.h>
#include <stdexcept>
namespace pm {
static void require(bool ok) {
    if (!ok)
        throw std::runtime_error("market-data signing failed");
}
std::vector<unsigned char> sign_market(std::string pem, const std::string &timestamp) {
    // Secret stores may collapse PEM newlines. Reconstruct only the armor separators.
    auto begin = pem.find("KEY-----"), end = pem.rfind("-----END");
    require(begin != std::string::npos && end != std::string::npos && begin + 8 < end);
    pem[begin + 8] = '\n';
    pem[end - 1] = '\n';
    auto bio = std::unique_ptr<BIO, decltype(&BIO_free)>(BIO_new_mem_buf(pem.data(), pem.size()),
                                                         BIO_free);
    require(bool(bio));
    auto key = std::unique_ptr<EVP_PKEY, decltype(&EVP_PKEY_free)>(
        PEM_read_bio_PrivateKey(
            bio.get(), nullptr, [](char *, int, int, void *) { return 0; }, nullptr),
        EVP_PKEY_free);
    OPENSSL_cleanse(pem.data(), pem.size());
    require(bool(key));
    bool rsa = EVP_PKEY_is_a(key.get(), "RSA");
    require(rsa || EVP_PKEY_is_a(key.get(), "ED25519"));
    auto ctx =
        std::unique_ptr<EVP_MD_CTX, decltype(&EVP_MD_CTX_free)>(EVP_MD_CTX_new(), EVP_MD_CTX_free);
    EVP_PKEY_CTX *params = nullptr;
    require(ctx && EVP_DigestSignInit(ctx.get(), &params, rsa ? EVP_sha256() : nullptr, nullptr,
                                      key.get()) == 1);
    if (rsa) {
        require(EVP_PKEY_CTX_set_rsa_padding(params, RSA_PKCS1_PSS_PADDING) > 0);
        require(EVP_PKEY_CTX_set_rsa_pss_saltlen(params, RSA_PSS_SALTLEN_DIGEST) > 0);
    }
    // INVARIANT: the signing interface cannot sign a caller-selected endpoint or method.
    require(!timestamp.empty() && timestamp.find_first_not_of("0123456789") == std::string::npos);
    auto text = timestamp + "GET/trade-api/ws/v2";
    size_t n = EVP_PKEY_get_size(key.get());
    std::vector<unsigned char> bytes(n);
    require(EVP_DigestSign(ctx.get(), bytes.data(), &n,
                           reinterpret_cast<const unsigned char *>(text.data()), text.size()) == 1);
    bytes.resize(n);
    return bytes;
}
std::vector<std::string> market_headers() {
    // Credentials stay in the recorder's environment. Never serialize secrets into a tape or log.
    auto id = std::getenv("KALSHI_API_KEY_ID"), key = std::getenv("KALSHI_PRIVATE_KEY");
    require(id && key && *id && std::string_view(id).find_first_of("\r\n") == std::string::npos);
    auto timestamp = std::to_string(std::chrono::duration_cast<std::chrono::milliseconds>(
                                        std::chrono::system_clock::now().time_since_epoch())
                                        .count());
    auto sig = sign_market(key, timestamp);
    std::string encoded(4 * ((sig.size() + 2) / 3) + 1, '\0');
    auto n =
        EVP_EncodeBlock(reinterpret_cast<unsigned char *>(encoded.data()), sig.data(), sig.size());
    require(n > 0);
    encoded.resize(n);
    return {std::string("KALSHI-ACCESS-KEY: ") + id, "KALSHI-ACCESS-TIMESTAMP: " + timestamp,
            "KALSHI-ACCESS-SIGNATURE: " + encoded};
}
} // namespace pm
