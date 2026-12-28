#pragma once
#include <string>
#include <vector>
namespace pm {
std::vector<unsigned char> sign_market(std::string pem, const std::string &timestamp);
std::vector<std::string> market_headers();
} // namespace pm
