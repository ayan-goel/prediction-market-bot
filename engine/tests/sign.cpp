#include "sign.hpp"
#include "check.hpp"
#include <algorithm>
#include <openssl/pem.h>
#include <openssl/rsa.h>
using namespace pm;
int main() {
    for (int kind : {EVP_PKEY_ED25519, EVP_PKEY_RSA}) {
        auto key = kind == EVP_PKEY_RSA ? EVP_RSA_gen(2048)
                                        : EVP_PKEY_Q_keygen(nullptr, nullptr, "ED25519");
        CHECK(key);
        BIO *buf = BIO_new(BIO_s_mem());
        CHECK(PEM_write_bio_PrivateKey(buf, key, nullptr, nullptr, 0, nullptr, nullptr));
        char *data = nullptr;
        auto len = BIO_get_mem_data(buf, &data);
        std::string pem(data, len);
        std::replace(pem.begin(), pem.end(), '\n', ' ');
        auto sig = sign_market(pem, "123");
        CHECK(!sig.empty());
        std::string message = "123GET/trade-api/ws/v2";
        auto ctx = EVP_MD_CTX_new();
        EVP_PKEY_CTX *params = nullptr;
        CHECK(EVP_DigestVerifyInit(ctx, &params, kind == EVP_PKEY_RSA ? EVP_sha256() : nullptr,
                                   nullptr, key) == 1);
        if (kind == EVP_PKEY_RSA) {
            CHECK(EVP_PKEY_CTX_set_rsa_padding(params, RSA_PKCS1_PSS_PADDING) > 0);
            CHECK(EVP_PKEY_CTX_set_rsa_pss_saltlen(params, RSA_PSS_SALTLEN_DIGEST) > 0);
        }
        CHECK(EVP_DigestVerify(ctx, sig.data(), sig.size(),
                               reinterpret_cast<unsigned char *>(message.data()),
                               message.size()) == 1);
        EVP_MD_CTX_free(ctx);
        BIO_free(buf);
        EVP_PKEY_free(key);
    }
    rejects([] { sign_market("invalid", "123"); });
}
