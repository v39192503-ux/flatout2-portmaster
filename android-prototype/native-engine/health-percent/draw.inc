    /* FO2_HEALTH_PERCENT_V068: only the valid, already-drawn healthbar tail.
       Stack offsets are those of 4BF940 after its 0x90 frame and 3 pushes. */
    {
        const uint32_t hp_sp = esp, hp_owner = ebx;
        const uint32_t hp_regs[7] = {eax, ecx, edx, ebx, ebp, esi, edi};
        const uint32_t hp_flags[4] = {_cf, _flag_a, _flag_b, _flag_k};
        const int hp_fcmp = _fpu_cmp;
        const uint32_t hp_tex = MEM32(hp_owner + 0x148);
        const uint32_t hp_frame = MEM8(hp_tex + 0x1C);
        const uint32_t hp_dims = MEM32(hp_tex + 4) + hp_frame * 8;
        const float hp_sx = *(float*)ADDR(hp_owner + 0xE00) * *(float*)ADDR(hp_sp + 0xB0);
        const float hp_sy = *(float*)ADDR(hp_owner + 0xE04) * *(float*)ADDR(hp_sp + 0xB4);
        const float hp_w = *(float*)ADDR(hp_dims) * hp_sx;
        const float hp_h = *(float*)ADDR(hp_dims + 4) * hp_sy;
        const float hp_x = *(float*)ADDR(hp_sp + 0xA4) * *(float*)ADDR(hp_owner + 0xE00) + hp_w * 0.5f;
        const float hp_y = *(float*)ADDR(hp_sp + 0xA8) * *(float*)ADDR(hp_owner + 0xE04) + hp_h * 0.5f;
        float hp_fraction = *(float*)ADDR(hp_sp + 0x14);
        if (__builtin_isfinite(hp_fraction) && __builtin_isfinite(hp_x) && __builtin_isfinite(hp_y)
            && hp_w > 0 && hp_w < 8192 && hp_h > 0 && hp_h < 1024
            && hp_sx > 0 && hp_sy > 0 && MEM32(0x8E8434)) {
            if (hp_fraction < 0) hp_fraction = 0;
            if (hp_fraction > 1) hp_fraction = 1;
            const unsigned hp_percent = (unsigned)(hp_fraction * 100.0f + 0.5f);
            esp -= 0x60;
            const uint32_t hp_scratch = esp;
            const uint32_t hp_string = hp_scratch + 0x40;
            unsigned hp_count = 0;
            if (hp_percent == 100) MEM16(hp_string + 2 * hp_count++) = '1';
            if (hp_percent >= 10) MEM16(hp_string + 2 * hp_count++) = (uint16_t)('0' + (hp_percent / 10) % 10);
            MEM16(hp_string + 2 * hp_count++) = (uint16_t)('0' + hp_percent % 10);
            MEM16(hp_string + 2 * hp_count++) = '%';
            MEM16(hp_string + 2 * hp_count) = 0;
            /* Exactly the font resource used by the original opponent name. */
            PUSH32(esp, 0x0066BDACu);
            PUSH32(esp, MEM32(0x8E8434));
            RECOMP_CALL(sub_00451840);
            RECOMP_FLAGS_IN();
            const uint32_t hp_font = eax;
            const float hp_nominal = hp_font ? *(float*)ADDR(hp_font + 0xC) : 0;
            const float hp_global = *(float*)ADDR(0x6993F8);
            const float hp_padding = hp_font ? *(float*)ADDR(hp_font + 0x10) : 0;
            if (hp_nominal > 0 && hp_nominal < 1024 && hp_global > 0 && hp_global < 16
                && __builtin_isfinite(hp_padding) && hp_padding > -1024 && hp_padding < 1024) {
                /* Pinned callers pass reverse=0 for opponents, 1 for the player derby bar. */
                const uint32_t hp_role = MEM32(hp_sp + 0xAC);
                const float hp_role_scale = hp_role == 0 ? 1.05f : hp_role == 1 ? 1.10f : 1.0f;
                const float hp_fsy = hp_h * 0.8f * 1.4f * 1.1f * hp_role_scale / hp_nominal;
                const float hp_fsx = hp_fsy * hp_sx / hp_sy;
                /* 54F050 adds padding*global*scaleY; 552E40 scales quad height.
                   FontMedium digit/% ink has symmetric 8px top/bottom margins. */
                const float hp_top = hp_y - hp_global * hp_fsy * (hp_padding + hp_nominal * 0.5f);
                PUSH32(esp, 0xFFFFFFFFu);
                esp -= 8;
                *(float*)ADDR(esp) = hp_fsx;
                *(float*)ADDR(esp + 4) = hp_fsy;
                edx = hp_scratch;
                ecx = hp_font;
                esi = 1; /* Audited native text alignment: center. */
                RECOMP_CALL(sub_00462D30);
                RECOMP_FLAGS_IN();
                /* 54E880: eax=UTF16; callee removes font, x, y arguments. */
                esp -= 12;
                MEM32(esp) = hp_font;
                *(float*)ADDR(esp + 4) = hp_x;
                *(float*)ADDR(esp + 8) = hp_top;
                eax = hp_string;
                RECOMP_CALL(sub_0054E880);
                RECOMP_FLAGS_IN();
                ecx = hp_scratch;
                RECOMP_CALL(sub_00462CD0);
                RECOMP_FLAGS_IN();
            }
        }
        esp = hp_sp;
        eax = hp_regs[0]; ecx = hp_regs[1]; edx = hp_regs[2]; ebx = hp_regs[3];
        ebp = hp_regs[4]; esi = hp_regs[5]; edi = hp_regs[6];
        _cf = hp_flags[0]; _flag_a = hp_flags[1]; _flag_b = hp_flags[2]; _flag_k = hp_flags[3];
        _fpu_cmp = hp_fcmp;
    }
