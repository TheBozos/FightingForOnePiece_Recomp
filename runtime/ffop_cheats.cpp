// Cheats, switched while playing from the Cheats tab of the settings window (F2), per side of the fight; the environment
// gives their values at launch (FFOP_NO_AI, FFOP_INFINITE_HEALTH, FFOP_ONE_HIT_KO). Off by default, never in the game's save.
//
// What the game keeps, from its own code:
// - Each fighter's controller (FighterInput, 0x1136A0, runs it each frame of a fight): its pad port at + 0x8 (0 the 1P
//   side, 1 the 2P side), its flags at + 0x14 (0x8000: the computer plays it, through the AI at 0x113858), and the frame's
//   buttons at + 0x120, which FighterInput turns into the presses and releases at + 0x124 and + 0x128.
// - The fight's health table at 0x565D38, 0x1D4 bytes per side: the health at + 0x0 of a full bar at + 0x4 (800). Damage
//   (0x1388D8: side, amount) takes the amount from it, never below 0, and Training (the mode at 0x525F64, 5) fills it again.
#include "ffop_port.h"

#include "ffop_functions.h"

#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

namespace ffop::cheats
{
    namespace
    {
        constexpr uint32_t kFighterInput = 0x001136A0u;
        constexpr uint32_t kFighterAi = 0x00113858u;
        constexpr uint32_t kDamage = 0x001388D8u;
        constexpr uint32_t kHealthTable = 0x00565D38u, kHealthStride = 0x1D4u, kHealthFull = 0x4u;
        constexpr uint32_t kPort = 0x8u, kFlags = 0x14u, kButtons = 0x120u;
        constexpr uint32_t kComputer = 0x8000u;
        constexpr uint32_t kFramesOutOfFight = 2u;

        std::atomic<bool> g_noAi{false};
        std::atomic<uint32_t> g_infiniteHealth{0u}, g_oneHitKo{0u}; // one bit per side (bit 0: 1P)
        std::atomic<int32_t> g_health[kSides] = {-1, -1};           // for the tab: < 0 not in a fight
        std::atomic<int32_t> g_full[kSides] = {0, 0};
        std::atomic<bool> g_computer[kSides] = {false, false};
        uint32_t g_frame = 0, g_lastInput = 0;
        bool g_inputSeen = false;
        bool g_log = false;

        template <typename T>
        T get(const uint8_t *rdram, uint32_t address)
        {
            T v;
            std::memcpy(&v, rdram + (address & 0x1FFFFFFu), sizeof(T));
            return v;
        }
        template <typename T>
        void put(uint8_t *rdram, uint32_t address, T v)
        {
            std::memcpy(rdram + (address & 0x1FFFFFFu), &v, sizeof(T));
        }

        // Digits 1 and 2 name the sides (FFOP_INFINITE_HEALTH=12: both), any other value but 0 both.
        uint32_t envSides(const char *name)
        {
            const char *value = std::getenv(name);
            if (!value || !*value || std::string(value).find_first_not_of('0') == std::string::npos)
                return 0u;
            uint32_t mask = 0u;
            for (const char *c = value; *c; ++c)
            {
                if (*c < '1' || *c > '0' + static_cast<int>(kSides))
                    return kAllSides;
                mask |= 1u << (*c - '1');
            }
            return mask;
        }

        void fighterInput(uint8_t *rdram, R5900Context *ctx, Runtime *runtime)
        {
            const uint32_t fighter = getRegU32(ctx, 4);
            const uint32_t port = get<uint32_t>(rdram, fighter + kPort);
            if (port < kSides)
                g_computer[port].store((get<uint32_t>(rdram, fighter + kFlags) & kComputer) != 0, std::memory_order_relaxed);
            g_lastInput = g_frame;
            g_inputSeen = true;
            func_0x1136a0(rdram, ctx, runtime);
        }

        void fighterAi(uint8_t *rdram, R5900Context *ctx, Runtime *runtime)
        {
            if (!g_noAi.load(std::memory_order_relaxed))
            {
                func_0x113858(rdram, ctx, runtime);
                return;
            }
            put<uint32_t>(rdram, getRegU32(ctx, 4) + kButtons, 0u);
            ctx->pc = getRegU32(ctx, 31);
        }

        void damage(uint8_t *rdram, R5900Context *ctx, Runtime *runtime)
        {
            const uint32_t side = getRegU32(ctx, 4);
            const int32_t amount = static_cast<int32_t>(getRegU32(ctx, 5));
            if (side < kSides && amount > 0)
            {
                const int32_t health = get<int32_t>(rdram, kHealthTable + side * kHealthStride);
                if (g_infiniteHealth.load(std::memory_order_relaxed) >> side & 1u)
                    setRegU32(ctx, 5, 0u);
                else if ((g_oneHitKo.load(std::memory_order_relaxed) >> side & 1u) && health > amount)
                    setRegU32(ctx, 5, static_cast<uint32_t>(health));
                if (g_log)
                    std::fprintf(stderr, "[ffop:cheats] frame %u: %uP takes %d of %d, %d left\n", g_frame, side + 1, amount,
                                 health, health - static_cast<int32_t>(getRegU32(ctx, 5)));
            }
            func_0x1388d8(rdram, ctx, runtime);
        }
    }

    bool noAi() { return g_noAi.load(std::memory_order_relaxed); }
    void setNoAi(bool on) { g_noAi.store(on, std::memory_order_relaxed); }
    uint32_t infiniteHealth() { return g_infiniteHealth.load(std::memory_order_relaxed); }
    void setInfiniteHealth(uint32_t sides) { g_infiniteHealth.store(sides & kAllSides, std::memory_order_relaxed); }
    uint32_t oneHitKo() { return g_oneHitKo.load(std::memory_order_relaxed); }
    void setOneHitKo(uint32_t sides) { g_oneHitKo.store(sides & kAllSides, std::memory_order_relaxed); }
    int32_t health(uint32_t side) { return g_health[side].load(std::memory_order_relaxed); }
    int32_t fullHealth(uint32_t side) { return g_full[side].load(std::memory_order_relaxed); }
    bool computerSide(uint32_t side) { return g_computer[side].load(std::memory_order_relaxed); }

    void frame(uint8_t *rdram)
    {
        ++g_frame;
        const bool fight = g_inputSeen && g_frame - g_lastInput <= kFramesOutOfFight;
        for (uint32_t side = 0; side < kSides; ++side)
        {
            const uint32_t entry = kHealthTable + side * kHealthStride;
            const int32_t full = get<int32_t>(rdram, entry + kHealthFull);
            g_full[side].store(fight ? full : 0, std::memory_order_relaxed);
            g_health[side].store(fight && full > 0 ? get<int32_t>(rdram, entry) : -1, std::memory_order_relaxed);
        }
    }

    void install(bozo::port::Registry &runtime)
    {
        const char *noAiValue = std::getenv("FFOP_NO_AI");
        g_noAi.store(noAiValue && *noAiValue && *noAiValue != '0');
        g_infiniteHealth.store(envSides("FFOP_INFINITE_HEALTH"));
        g_oneHitKo.store(envSides("FFOP_ONE_HIT_KO"));
        const char *log = std::getenv("FFOP_CHEATS_LOG");
        g_log = log && *log && *log != '0';
        runtime.registerFunction(kFighterInput, &fighterInput);
        runtime.registerFunction(kFighterAi, &fighterAi);
        runtime.registerFunction(kDamage, &damage);
    }
}
