#pragma once

#include "bozo/context.h"
#include "bozo/port.h"
#include "bozo/render/renderer.h"

#include <memory>
#include <vector>

namespace ffop::frame
{
    // The load meter's T3 reads answered natively (true when `pc` is one).
    bool instruction(R5900Context *ctx, Runtime *runtime, uint32_t pc);
    void install(bozo::port::Registry &runtime);
}

namespace ffop::vu0
{
    void install(bozo::port::Registry &runtime);
}

namespace ffop::draw2d
{
    // The frame's end: the 2D still pending is drawn, the frame published and the next one begun.
    void present();
    // A batch drawn with the 2D at the next splice, after what is pending.
    void queue(const bozo::render::Material &material, std::vector<bozo::render::Vertex> &&vertices,
               std::shared_ptr<const bozo::render::Texture> texture);
    void install(bozo::port::Registry &runtime);
    void installText(bozo::port::Registry &runtime);
}

namespace ffop::draw3d
{
    void install(bozo::port::Registry &runtime);
}

namespace ffop::movies
{
    // The player's T0 accesses answered natively (true when `pc` is one).
    bool instruction(R5900Context *ctx, Runtime *runtime, uint32_t pc);
    // A game frame's end: the movie picture under the frame is dropped once the pictures have stopped coming.
    void frameEnd();
    void install(bozo::port::Registry &runtime);
}

// Cheats (ffop_cheats.cpp), by side of the fight (bit 0 the 1P side, bit 1 the 2P side): read on the game's thread, set from
// any thread (the settings window's Cheats tab).
namespace ffop::cheats
{
    constexpr uint32_t kSides = 2u, kAllSides = 3u;
    void install(bozo::port::Registry &runtime);
    // A game frame's end: the health the tab shows.
    void frame(uint8_t *rdram);
    // The computer's fighters do nothing (FFOP_NO_AI=1).
    bool noAi();
    void setNoAi(bool on);
    // Those sides take no damage (FFOP_INFINITE_HEALTH=1, 2 or 12).
    uint32_t infiniteHealth();
    void setInfiniteHealth(uint32_t sides);
    // Those sides lose the round to their first hit (FFOP_ONE_HIT_KO=1, 2 or 12).
    uint32_t oneHitKo();
    void setOneHitKo(uint32_t sides);
    // As the last frame end found them: a side's health (< 0 outside a fight) and its full bar, whether the computer plays it.
    int32_t health(uint32_t side);
    int32_t fullHealth(uint32_t side);
    bool computerSide(uint32_t side);
}

namespace ffop::graphics
{
    struct DispEnv
    {
        uint64_t pmode, smode2, dispfb, display, bgcolor;
    };
    extern DispEnv g_display;

    void install(bozo::port::Registry &runtime);
}
