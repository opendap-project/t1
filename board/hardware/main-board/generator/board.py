"""The T1 main board's schematic: the board plugin odw sch generate runs (plugin API 1).

    odw sch generate board/hardware/main-board/schematic.toml [--check]

schematic.toml (beside this folder) names the project and the libraries; this plugin draws the board on the
engine (tools electronics/schematic/gen, docs/specs/schematic-generator.md) from the board's data: the pinout
(hardware/pinout/pinout.csv), the expander ports (interfaces/soc-balls/expander.toml), the rails
(power/rails.toml), the net classes (hardware/rules/netclasses.toml), the variant files (hardware/variants/*.toml)
and the block definitions in this folder (blocks_*.py, parts.py), whose values cite the board documents and data
sheets. Outputs, written through the engine into hardware/main-board/: the .kicad_pro, every .kicad_sch,
sym-lib-table, fp-lib-table, the [schematic] table of t1-main-board.craft.toml (the craft check configuration),
and the project-local library in hardware/lib/. Edit the plugin, never the outputs, and run it again.
"""

from __future__ import annotations

import glob
import os
import posixpath
import sys
import tomllib
import types

import eng
from powerdata import RAILS

API = 1
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(HERE)                  # hardware/main-board
HW = os.path.dirname(PROJECT_DIR)                    # hardware


def ddr_order():
    """Sheet-pin order for the LPDDR4X interface: channel A, then B, each CA then byte lanes."""
    order = {}
    k = 0
    for ch in ("A", "B"):
        names = [f"DDR_A{i}_{ch}" for i in range(6)] + [f"DDR_CS0_{ch}_N", f"DDR_CKE0_{ch}", f"DDR_ODT0_CA_{ch}",
                                                       f"DDR_CLKP_{ch}", f"DDR_CLKN_{ch}"]
        for lane in (0, 1):
            names += [f"DDR_DQ{lane * 8 + i}_{ch}" for i in range(8)]
            names += [f"DDR_DM{lane}_{ch}", f"DDR_DQS{lane}P_{ch}", f"DDR_DQS{lane}N_{ch}"]
        for nm in names:
            order[nm] = (0, k)
            k += 1
    order["DDR_RESET_N"] = (0, k)
    k += 1
    for nm in ["EMMC_CLK", "EMMC_CMD"] + [f"EMMC_D{i}" for i in range(8)] + ["EMMC_RST_N", "EMMC_DS"]:
        order[nm] = (1, k)
        k += 1
    return order


def bus_aliases():
    """Project bus aliases (CRAFT-84): each LPDDR4X channel, the eMMC bus, each I2C bus and the
    control lines between the SoC and each block cross the hierarchy as one bus; inside a sheet
    the members keep local labels at their pins. DDR_RESET_N, the DRAM's one reset, rides with
    channel A."""
    import blocks_instr
    order = sorted(ddr_order().items(), key=lambda kv: kv[1])
    return {"DDR_CHA": [n for n, (g, _) in order if g == 0 and n.endswith("_A") or n.endswith("_A_N")]
            + ["DDR_RESET_N"],
            "DDR_CHB": [n for n, (g, _) in order if g == 0 and n.endswith("_B") or n.endswith("_B_N")],
            "EMMC": [n for n, (g, _) in order if g == 1],
            "I2C0": ["I2C0_SCL", "I2C0_SDA"],
            "I2C1": ["I2C1_SCL", "I2C1_SDA"],
            "I2C2": ["I2C2_SCL", "I2C2_SDA"],
            "AUDIO_I2S": ["I2S_BCLK", "I2S_LRCK", "I2S_SDO0", "DSD_L", "DSD_R"],
            "AUDIO_CTL": ["DAC_I2C_SCL", "DAC_I2C_SDA", "DAC_RST_N", "DAC_INT_N", "DAC_VP_EN", "DAC_DIG_EN",
                          "AUDIO_LN_EN", "MCLK441_EN", "MCLK48_EN", "MCLK_DIV_RUN", "HPA_RAIL_EN", "HPA_LDO_DRV_EN", "HPA_LDO_EN",
                          "HPA_SE_DRV_EN", "HPA_SE_EN", "HPA_BAL_DRV_EN", "HPA_BAL_EN"],
            "HP_SE": ["HPSE_L", "HPSE_R", "HPSE_REF_L", "HPSE_REF_R"],
            "DAC_L_OUT": ["DACL_AOUT_P", "DACL_AOUT_N"],
            "DAC_R_OUT": ["DACR_AOUT_P", "DACR_AOUT_N"],
            "HP_BAL": ["HPBAL_L_P", "HPBAL_L_N", "HPBAL_R_P", "HPBAL_R_N"],
            "PMIC_CTL": ["CLK32K_PMIC", "PMIC_INT_N", "PMIC_SLEEP", "SOC_RESET_N"],
            "USB": ["USBC_DP", "USBC_DM", "USBC_VBUSDET", "HAT_USB3_SSTX_P", "HAT_USB3_SSTX_N", "HAT_USB3_SSRX_P",
                    "HAT_USB3_SSRX_N", "HAT_USB3_DP", "HAT_USB3_DM"],
            "IO_IRQ": ["CHG_INT_N", "USBC_INT_N", "HAT_PD_INT_N", "EXP_INT_N", "IMU_INT1"],
            "IMON": ["EFUSE_VBUS_IMON", "EFUSE_HAT5V_IMON"],
            "WL": ["WL_SD_CLK", "WL_SD_CMD", "WL_SD_D0", "WL_SD_D1", "WL_SD_D2", "WL_SD_D3", "BT_UART_TXD",
                   "BT_UART_RXD", "BT_UART_CTS", "BT_UART_RTS", "WL_WAKE_OUT", "BT_WAKE_OUT", "BT_WAKE_IN"],
            "FP": [f"FP_DSI_{l}_{p}" for l in ("CLK", "D0", "D1", "D2", "D3") for p in ("P", "N")]
            + ["FP_I2C_SCL", "FP_I2C_SDA", "FP_SPI_SCLK", "FP_SPI_MOSI", "FP_SPI_MISO", "FP_SPI_CS_N", "FP_DBI_DC",
               "FP_TP_INT", "FP_TP_RST_N", "FP_LCD_RST_N", "FP_LCD_TE", "FP_HID_INT_N", "FP_ALS_INT_N", "BL_PWM",
               "MIC_EN", "PDM_CLK0", "PDM_DATA0"],
            "EXP_IO": ["FP_IO_EN", "HAT_VBUS_DISCH", "HAT5V_DRV_EN", "HAT5V_EN", "USB_SRC_ON", "THERM_TRIP", "THERM_TRIP_N", "HAPTIC_EN", "WL_PWR_EN",
                       "WL_PD_HOLD_N", "HP_DET_SE", "HP_DET_BAL", "FP_DET_N", "FP_GPIO0", "FP_PRIV_IND_RB", "FP_PRIV_IND",
                       "EFUSE_HAT5V_FLT_N", "EFUSE_5V_FLT_N", "EFUSE_VBUS_FLT_N"],
            "SDMMC0": ["SD_CLK", "SD_CMD", "SD_D0", "SD_D1", "SD_D2", "SD_D3", "SD_DET_N"],
            "SPK_I2S": ["SPK_BCLK", "SPK_LRCK", "SPK_SDIN", "SPK_SD_MODE"],
            # the root's SoC symbol stays within its row: control lines of the I2C2 and button blocks
            "KEYS": ["PWRON_N", "SARADC_VOLUP", "VOLDN_N", "ACTION_BTN_N", "COVER_DET_N"],
            "NFC": ["NFC_FD_N"],
            "TPM": ["TPM_RST_N", "TPM_PIRQ_N"],
            "LED": ["LED_R", "LED_G", "LED_B"],
            "DEBUG": ["DBG_UART_TX", "DBG_UART_RX"] + blocks_instr.spare_pads(),
            "RP": ["RP_UART_TX", "RP_UART_RX", "RP_IRQ", "RP_RUN", "RP_SWCLK", "RP_SWDIO", "RP_BOOTSEL_DRV",
                   "RP_PWR_EN", "RP_USB_DP", "RP_USB_DM"]}


def base_variant():
    """The name of the base design's variant: the variant file of kind "full" (CRAFT-147). The title
    block shows it as Variant on a plot of the base design (libs' kicad/ drawing sheet reads the
    project text variable OPENDAP_BASE_VARIANT when KiCad's ${VARIANT} is empty)."""
    for p in sorted(glob.glob(os.path.join(HW, "variants", "*.toml"))):
        with open(p, "rb") as fh:
            d = tomllib.load(fh)
        if d.get("kind") == "full":
            return d["name"]
    raise SystemExit("generator: no variant file of kind \"full\" in hardware/variants/")


# Output modules (feature blocks #51, #52): a parent and its children share one state in every
# variant, so an output is fitted or left off whole (amplifier stage and jack together).
OUTPUT_MODULES = {"blk.hp-out-se": ("blk.hpa-se", "blk.jack-se"),
                  "blk.hp-out-bal": ("blk.hpa-bal", "blk.jack-bal")}


def module_findings(variant):
    """The output modules whose parent and children disagree in one variant file (fit and alternate
    count as fitted)."""
    blocks = variant.get("blocks", {})

    def fitted(b):
        return blocks.get(b, {}).get("state", "fit") != "dnp"
    out = []
    for parent, kids in OUTPUT_MODULES.items():
        states = {b: fitted(b) for b in (parent, *kids)}
        if len(set(states.values())) > 1:
            out.append(f"{variant.get('name')}: {parent} and its children differ: " +
                       ", ".join(f"{b} {'fit' if v else 'dnp'}" for b, v in states.items()))
    return out


def variant_files(folder=None):
    out, bad = {}, []
    for p in sorted(glob.glob(os.path.join(folder or os.path.join(HW, "variants"), "*.toml"))):
        with open(p, "rb") as fh:
            d = tomllib.load(fh)
        bad += module_findings(d)
        if d.get("kind") != "full":       # the base design is the full variant (CRAFT-147)
            out[d["name"]] = d
    if bad:
        raise SystemExit("generator: output modules fitted in part:\n  " + "\n  ".join(bad))
    return out


def on_place(block, ref, f, value):
    """Each placed part's fields after the catalog's: the board's area swaps (parts.area_swap), then its land
    in the project library when the stock land's silk is under 0.15 mm (pcb/silklands.py, localparts) or its maker's
    land differs from KiCad's (pcb/makerlands.py)."""
    import localparts
    import makerlands
    import silklands
    from parts import area_swap
    f = area_swap(block, ref, f, value)
    if f.get("Footprint"):
        stock = f["Footprint"]
        f["Footprint"] = silklands.board_fpid(stock)
        if makerlands.covers(stock):        # the maker's land (pcb/makerlands.py, placement v1 decision 23)
            f["Footprint"] = makerlands.board_fpid(stock)
        if f["Footprint"] != stock:
            localparts.write_silk_land(stock)
    return f


def board_setup_rules(pro_text):
    """The project file with KiCad's Board Setup minimums at the fab rules' floor (tools' odw dru boardsetup, the
    release board/component.toml pins; the manifest t1-main-board.dru.toml sets board_setup = true)."""
    sys.path.insert(0, HW)
    import consumes
    sys.path.insert(0, os.path.join(consumes.dir("tools"), "electronics", "pcb", "dru"))
    import boardsetup
    with open(os.path.join(HW, "main-board", "t1-main-board.kicad_dru"), encoding="utf-8") as fh:
        return boardsetup.applied(pro_text, fh.read())


def build(proj, api):
    eng.bind(api)
    import parts
    with open(os.path.join(HW, "bom", "second-sources.toml"), "rb") as fh:
        second = tomllib.load(fh)["parts"]
    api.configure(rails=RAILS, second_sources=second, on_place=on_place,
                  catalog=types.SimpleNamespace(parts=parts.PARTS, fields=parts.fields, compact=parts.compact),
                  layout_debug=bool(os.environ.get("T1_LAYOUT_DEBUG")))
    import blocks_audio
    import blocks_audio_jacks
    import blocks_audio_rails
    import blocks_audio_source
    import blocks_audio_stage
    import blocks_charger
    import blocks_faceplate
    import blocks_instr
    import blocks_thermal
    import blocks_io
    import blocks_mem
    import blocks_power
    import blocks_radio
    import blocks_shields
    import blocks_should
    import blocks_soc
    import blocks_usb
    import localparts
    import overview
    from draw import finalize_tables, local_flags
    files, library = api.files, api.library

    localparts.write()
    variants = variant_files()
    proj.order = ddr_order()
    proj.aliases = bus_aliases()
    root = proj.sheet("t1-main-board.kicad_sch", "root", "Block diagram",
                      "The main board's blocks in signal-flow order, with the power and interconnect overviews", "A3")
    power = proj.sheet("power.kicad_sch", "power", "Power overview",
                       "Rails of the main board drawn so far: source, switch, consumers, net class and measurement", "A3")
    inter = proj.sheet("interconnect.kicad_sch", "interconnect", "Interconnect overview",
                       "External connections of the main board: one pin map per connector", "A4")
    charger, ckids, gauge = blocks_charger.sheets(proj)
    vsys_lv = blocks_power.sheet_vsys_lv(proj)
    v3v3 = blocks_power.sheet_3v3(proj)
    pmic = blocks_power.sheet_pmic(proj)
    vcpu = blocks_power.sheet_vdd_cpu(proj)
    soc, subs, soc_sym, nets = blocks_soc.build(proj, variants)
    ddr = blocks_mem.sheet_lpddr4x(proj)
    emmc = blocks_mem.sheet_emmc(proj)
    audio, akids, jse, jbal = blocks_audio.sheets(proj)
    usbc, p5v1, vout, hat5v, hats = blocks_usb.sheets(proj)
    radio, rkids, ant = blocks_radio.sheets(proj)
    fpc, fpd, fpb, fpk, mic = blocks_faceplate.sheets(proj)
    exp, bid, imu, spk, sd = blocks_io.sheets(proj)
    hap, tpm, tag, rp = blocks_should.sheets(proj)
    btn = blocks_io.sheets_buttons(proj)
    cmon, led, dbg, cov, amb, rom = blocks_instr.sheets(proj)
    tbs = blocks_thermal.sheets(proj)
    shd = blocks_shields.sheet(proj)

    # the root in reading rows (CRAFT-111): overviews in the top row; then power blocks as power
    # flows; then the SoC and its memories. A list stacks its sheets in one column.
    rows = [("Overviews, then the power blocks in the order power flows",
             [power, inter, charger, gauge, vsys_lv, v3v3, pmic, vcpu]),
            ("SoC, memory, the coprocessor and MaskROM entry; audio, from the DACs to the jacks; instrumentation and debug",
             [soc, [ddr, emmc], [audio, amb], [jse, jbal], [rp, rom], [None, cmon], [None, dbg]]),
            ("USB ports (the 5.1 V source, USB-C, the HAT port) and the radio",
             [p5v1, vout, usbc, hats, hat5v, radio, ant]),
            ("Faceplate interface; control, storage and sensors; the shield frames", [[fpc, fpd, mic], [fpb, fpk, led], [spk, sd, exp], [bid, imu, hap], [tpm, tag, btn], [cov], [shd]])]

    kids = {charger: [ckids[k] for k in blocks_charger.KIDS], soc: [subs[n] for n, *_ in blocks_soc.SUBS],
            audio: [akids[k] for k in blocks_audio.reading_order()],
            rp: [rp.kids["rp2354-core"], rp.kids["rp2354-power"]],
            btn: [tbs],    # blk.thermal-backstop under the last root sheet: its references come last (ADR 0037)
            radio: [rkids[k] for k in blocks_radio.KIDS]}
    # page numbers follow the root's reading order, each parent's sub-sheets right after it
    reading = [root] + [x for b in overview.reading_order(rows) for x in [b] + kids.get(b, [])]
    proj.number(reading)
    for s in proj.sheets:
        s.base = int(s.page) * 100
    for s in subs.values():            # blk.soc's sub-sheets share the SoC's hundred-block
        s.base, s.counters = soc.base, soc.counters
    for s in rp.kids.values():       # one RP2354A reference over its sub-sheets, as the SoC's
        s.base, s.counters = rp.base, rp.counters

    blocks_charger.draw_parent(charger)
    blocks_charger.draw_input(ckids["charger-input"], variants)
    blocks_charger.draw_core(ckids["charger-core"], variants)
    blocks_charger.draw_battery(ckids["charger-battery"], variants)
    blocks_charger.draw_gauge(gauge, variants)
    blocks_power.draw_vsys_lv(vsys_lv, variants)
    blocks_power.draw_3v3(v3v3, variants)
    blocks_power.draw_pmic(pmic, variants)
    blocks_power.draw_vdd_cpu(vcpu, variants)
    blocks_soc.draw(proj, soc, subs, soc_sym, nets, variants)
    blocks_mem.draw_lpddr4x(ddr, variants)
    blocks_mem.draw_emmc(emmc, variants)
    blocks_audio.draw_parent(audio)
    blocks_audio_source.draw_supply(akids["audio-supply"], variants)
    blocks_audio_source.draw_mclk(akids["mclk"], variants)
    blocks_audio_source.draw_dac(akids["dac-l"], variants, "L")
    blocks_audio_source.draw_dac(akids["dac-r"], variants, "R")
    blocks_audio_rails.draw_rails_parent(akids["hpa-rails"])
    blocks_audio_rails.draw_rails(akids["hpa-rails-pre"], variants)
    blocks_audio_rails.draw_ldos(akids["hpa-rails-ldo"], variants)
    blocks_audio_stage.draw_stage(akids["hpa-se"], variants, "se")
    blocks_audio_stage.draw_bal_parent(akids["hpa-bal"], variants)
    blocks_audio_stage.draw_stage(akids["hpa-bal-l"], variants, "bal", "L")
    blocks_audio_stage.draw_stage(akids["hpa-bal-r"], variants, "bal", "R")
    blocks_audio_jacks.draw_jack_se(jse, variants)
    blocks_audio_jacks.draw_jack_bal(jbal, variants)
    blocks_usb.draw_pwr_5v1(p5v1, variants)
    blocks_usb.draw_usbc(usbc, variants)
    blocks_usb.draw_usb_vbus_out(vout, variants)
    blocks_usb.draw_hat_5v(hat5v, variants)
    blocks_usb.draw_hat_signals(hats, variants)
    blocks_radio.draw_parent(radio)
    blocks_radio.draw_module(rkids["radio-module"], variants)
    blocks_radio.draw_power(rkids["radio-power"], variants)
    blocks_radio.draw_antennas(ant, variants)
    blocks_faceplate.draw_connector(fpc, variants)
    blocks_faceplate.draw_display(fpd, variants)
    blocks_faceplate.draw_backlight(fpb, variants)
    blocks_faceplate.draw_controls(fpk, variants)
    blocks_faceplate.draw_mic(mic, variants)
    blocks_io.draw_expander(exp, variants)
    blocks_io.draw_board_id(bid, variants)
    blocks_io.draw_microsd(sd, variants)
    blocks_io.draw_imu(imu, variants)
    blocks_io.draw_speaker(spk, variants)
    blocks_should.draw_haptics(hap, variants)
    blocks_should.draw_tpm(tpm, variants)
    blocks_should.draw_tag(tag, variants)
    blocks_io.draw_buttons(btn, variants)
    blocks_should.draw_rp2354(rp, variants)
    blocks_instr.draw_current_monitors(cmon, variants)
    blocks_instr.draw_status_led(led, variants)
    blocks_instr.draw_cover_detect(cov, variants)
    blocks_thermal.draw_thermal_backstop(tbs, variants)
    blocks_instr.draw_mic_ambient(amb, variants)
    blocks_instr.draw_maskrom(rom, variants)
    blocks_shields.draw(shd, variants)
    blocks_instr.draw_debug(dbg, variants)
    for s in proj.sheets:
        if s.role.startswith("blk."):
            finalize_tables(s)
            local_flags(s)
    overview.draw_power(power)
    overview.draw_interconnect(inter)

    for s in [power, inter, charger, gauge, vsys_lv, v3v3, pmic, vcpu, soc, ddr, emmc, audio, jse, jbal,
              p5v1, usbc, vout, hat5v, hats, radio, ant, fpc, fpd, fpb, fpk, mic, exp, bid, sd, imu, spk, hap, tpm, tag, btn, rp, cmon, led, dbg, cov, amb, rom, shd]:
        root.child(s, 0, 0, w=25.4)
    for name, *_ in blocks_soc.SUBS:
        soc.child(subs[name], 0, 0, w=76.2)
    for k in blocks_radio.KIDS:
        radio.child(rkids[k], 0, 0, w=50.8)
    for k in blocks_charger.KIDS:
        charger.child(ckids[k], 0, 0, w=50.8)
    btn.child(tbs, 0, 0, w=50.8)
    for k in ("rp2354-core", "rp2354-power"):
        rp.child(rp.kids[k], 0, 0, w=50.8)
    for k in blocks_audio.KIDS:
        audio.child(akids[k], 0, 0, w=50.8)
    for k in blocks_audio.RAIL_KIDS:
        akids["hpa-rails"].child(akids[k], 0, 0, w=50.8)
    for k in blocks_audio.BAL_KIDS:
        akids["hpa-bal"].child(akids[k], 0, 0, w=50.8)
    block_folders(root, (power, inter))
    proj.resolve()
    proj.apply_aliases()
    auto_sides(proj, root, soc, [ddr, emmc])
    proj.layout_children()
    overview.layout_rows(root, rows)
    overview.check_reading(root)
    overview.layout_column(soc, start=27.94, x=25.4, y_max=160.0)
    overview.layout_column(radio, start=27.94, x=25.4, y_max=160.0)
    overview.layout_column(charger, start=27.94, x=25.4, y_max=160.0)
    overview.layout_column(rp, start=27.94, x=25.4, y_max=160.0)
    overview.layout_column(audio, start=27.94, x=25.4, y_max=160.0)
    overview.layout_column(akids["hpa-rails"], start=27.94, x=25.4, y_max=160.0)
    overview.layout_column(akids["hpa-bal"], start=27.94, x=25.4, y_max=160.0)
    overview.layout_column(btn, start=86.36, x=170.18, y_max=130.0)    # below the Vol- pull-up, above the notes
    proj.assign_paths()
    overview.draw_root(root)

    api.render(proj)
    classes, pats = files.netclasses(os.environ.get("T1_NETCLASSES") or os.path.join(HW, "rules", "netclasses.toml"),
                                     zone_patterns(proj))
    api.write("t1-main-board.kicad_pro", board_setup_rules(files.project_file(
        classes, pats, "${ODAP_LIBS_DIR}/kicad/drawing-sheets/opendap.kicad_wks", proj.aliases, text_variables(),
        {"unconnected_items": "warning"})))
    api.write("sym-lib-table", files.sym_table())
    api.write("fp-lib-table", files.fp_table())
    write_craft_config(api, proj)
    unused = sorted(set(library.SECOND_SOURCES) - library.SECOND_SOURCES_USED)
    if unused:
        raise SystemExit(f"generator: hardware/bom/second-sources.toml names parts the board does not place "
                         f"(or always overrides): {', '.join(unused)}")


def text_variables():
    """The project's text variables, which libs' drawing sheet shows in the title block (CRAFT-147: the base
    variant when KiCad's ${VARIANT} is empty)."""
    return {"OPENDAP_PROJECT": "OpenDAP T1", "OPENDAP_BOARD": "main board", "OPENDAP_LICENCE": "CERN-OHL-S-2.0",
            "OPENDAP_SOURCE": "github.com/opendap-project/t1", "OPENDAP_BASE_VARIANT": base_variant(),
            "OPENDAP_KICAD_3DMODELS": "${ODAP_LIBS_DIR}/kicad/3dmodels"}


def zone_patterns(proj):
    """Zone net classes (floorplan v1 §2, §4; PCB-S-16, S-17): every net but GND carries the class
    of each zone whose blocks it touches, ZONE_<NAME>, and a rail (power symbol) used in more than
    one zone carries ZONE_SHARED instead, since planes and pours deliver it. A block's zone is the
    placement plan's (pcb/plan.py, with its moves against the floorplan); the faceplate connector's
    sheet also touches the faceplate zone (the FH35C and its ESD, ADR 0016 item 1). Nets KiCad names
    from a pin (`Net-(R1-Pad1)`, `unconnected-(…)`) take the zone of the part's sheet. Patterns match the net's last
    path element, so they hold wherever KiCad names a hierarchical net."""
    sys.path.insert(0, os.path.join(HERE, "..", "pcb"))
    import plan   # noqa: E402  (pure data: the zone of every block)
    zones_of = {}
    for s in proj.sheets:
        z = plan.ZONE_OF_BLOCK.get(s.block) if s.block else None
        if z:
            zones_of[s] = {z, "FACEPLATE"} if s.block == "blk.fp-connector" else {z}
    net_zones = {}
    for s, zs in zones_of.items():
        for net in [p.net for p in s.points] + sorted(s.rails_here):
            net_zones.setdefault(net, set()).update(zs)
    rails = set(RAILS) | set(proj.rails_used)
    out = {}
    for net in sorted(net_zones):
        if net == "GND":
            continue
        zs = net_zones[net]
        if net in rails:
            cls = ["ZONE_SHARED"] if len(zs) > 1 else ["ZONE_" + next(iter(zs))]
            pat = net
        else:
            cls = ["ZONE_" + z for z in sorted(zs)]
            pat = "*/" + net
        for c in cls:
            out.setdefault(c, []).append(pat)
    units = {}
    for s in proj.sheets:
        for pl in s.placed:
            units[pl.ref] = units.get(pl.ref, 0) + 1
    for s, zs in sorted(zones_of.items(), key=lambda kv: kv[0].key):
        for ref in sorted({pl.ref for pl in s.placed if not pl.ref.startswith("#")}):
            sep = ("-", ".") if units[ref] > 1 else ("-",)    # a unit of a multi-unit part: `U1101.Codec-…`
            for z in sorted(zs):
                for head in ("Net-(", "unconnected-("):
                    out.setdefault("ZONE_" + z, []).extend(head + ref + c + "*" for c in sep)
    return out


def block_folders(root, overviews):
    """Each block on the root keeps its sheet and every sheet under it in a folder named after the block's sheet
    (charger/charger.kicad_sch, charger/charger-core.kicad_sch); the root and the overviews stay at the top. A
    sheet's uuids derive from its file's name, so the folder changes only where the files are."""
    def tree(s):
        return [s] + [d for cs in s.children for d in tree(cs.sheet)]
    for cs in root.children:
        if cs.sheet not in overviews and cs.sheet.children:
            folder = posixpath.splitext(cs.sheet.name)[0]
            for s in tree(cs.sheet):
                s.name = f"{folder}/{posixpath.basename(s.name)}"


SOC_RIGHT = {"{DEBUG}", "PDM_CLK1", "PDM_DATA1"}


def auto_sides(proj, root, soc, memories):
    """On the root, a bidirectional or passive sheet pin faces the block it connects to. The SoC
    keeps its right edge for the memory buses, wired pin for pin, and for the links whose only
    block sits right of it in its own row (SOC_RIGHT: the debug pads, the ambient microphone), so
    the left edge, the tallest, does not grow; its other links go left."""
    xs = {cs.sheet: cs.x for cs in root.children}
    mem_nets = {p[0] for cs in root.children if cs.sheet in memories for p in cs.pins}
    for cs in root.children:
        for pin in cs.pins:
            net, shape = pin[0], pin[1]
            if shape in ("bidirectional", "passive") and pin[2] != "top":
                if cs.sheet is soc:
                    pin[2] = "right" if net in mem_nets or net in SOC_RIGHT else "left"
                    continue
                partners = [o for o in root.children if o is not cs and any(p[0] == net for p in o.pins)]
                if partners:
                    pin[2] = "right" if max(xs[o.sheet] for o in partners) > cs.x else "left"


MARK = "# ---- [schematic]: written by generator/board.py from the drawn sheets; edit the generator, not below."


def write_craft_config(api, proj):
    """The [schematic] table of the craft check configuration (rails and each block's interface,
    CRAFT-85, -112), written into t1-main-board.craft.toml below MARK. Everything above MARK (the
    target level and the mirrored blocks) is kept as written by hand."""
    head = api.read("t1-main-board.craft.toml").split(MARK)[0].rstrip("\n")
    lines = [head, "", MARK, "[schematic]",
             "rails = [" + ", ".join(f'"{r}"' for r in RAILS) + "]",
             'netclasses = "../rules/netclasses.toml"', ""]
    for s in proj.sheets:
        if s.role.startswith("blk.") and s.parent is not None:
            cs = next(c for c in s.parent.children if c.sheet is s)
            names = [p[0] for p in cs.pins]
            lines += ["[[schematic.block]]", f'id = "{s.role}"',
                      "interface = [" + ", ".join(f'"{x}"' for x in names) + "]", ""]
    api.write("t1-main-board.craft.toml", "\n".join(lines))
