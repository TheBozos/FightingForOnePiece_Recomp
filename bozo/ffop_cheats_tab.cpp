#include "ffop_settings.h"

#include "ffop_port.h"

#include "bozo/app/settings_tabs.h"

#include <imgui.h>

#include <cstdio>
#include <cstdlib>

namespace ffop::settings
{
    namespace
    {
        void launchValue(const char *variable)
        {
            const char *value = std::getenv(variable);
            if (value && *value)
            {
                ImGui::SameLine();
                ImGui::TextDisabled("(%s=%s at launch)", variable, value);
            }
        }

        void bySide(const char *label, const char *variable, uint32_t (*get)(), void (*set)(uint32_t))
        {
            ImGui::PushID(label);
            uint32_t sides = get();
            ImGui::TextUnformatted(label);
            for (uint32_t side = 0; side < cheats::kSides; ++side)
            {
                ImGui::SameLine(side == 0 ? 160.0f : 0.0f);
                bool on = sides >> side & 1u;
                char name[8];
                std::snprintf(name, sizeof(name), "%uP", side + 1);
                if (ImGui::Checkbox(name, &on))
                    sides = on ? sides | 1u << side : sides & ~(1u << side);
            }
            set(sides);
            launchValue(variable);
            ImGui::PopID();
        }

        void draw()
        {
            const bool fight = cheats::health(0) >= 0;
            ImGui::TextDisabled(fight ? "In a fight: changes apply at once."
                                      : "They act in a fight. Not saved: off at each launch unless an FFOP_ variable turns one on.");
            bool noAi = cheats::noAi();
            if (ImGui::Checkbox("The computer's fighters do nothing", &noAi))
                cheats::setNoAi(noAi);
            launchValue("FFOP_NO_AI");
            ImGui::TextDisabled("Its buttons held released: it stands, never attacks or guards.");
            ImGui::SeparatorText("By side");
            bySide("Infinite health", "FFOP_INFINITE_HEALTH", &cheats::infiniteHealth, &cheats::setInfiniteHealth);
            bySide("One-hit KO", "FFOP_ONE_HIT_KO", &cheats::oneHitKo, &cheats::setOneHitKo);
            ImGui::TextDisabled("Infinite health: the hits take nothing from the bar. One-hit KO: the first hit empties it.");
            if (fight)
                for (uint32_t side = 0; side < cheats::kSides; ++side)
                    ImGui::Text("%uP (%s): health %d of %d", side + 1, cheats::computerSide(side) ? "computer" : "pad",
                                cheats::health(side), cheats::fullHealth(side));
        }
    }

    void installCheats() { bozo::app::ui::registerTab("Cheats", &draw); }
}
