#pragma once
#include "wire.hpp"
#include <stop_token>
namespace pm {
void listen(std::stop_token stop, bool k, const Index &ids, const Emit &emit);
}
