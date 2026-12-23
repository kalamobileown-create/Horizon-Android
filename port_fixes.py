#!/usr/bin/env python3
"""Mechanical 26.3 -> 26.4 fixes for Horizon's Java helpers. Run from the repo root."""
import pathlib
import re

FIXES = {
    "ServerLevel constructor": (
        re.escape("super(null,null,null,null,null,null,false,0L,List.of(),false)"),
        "super(null,null,null,null,null,null,List.of(),false)"),
    "Level constructor": (
        re.escape("super(null,null,null,null,false,false,0L,0)"),
        "super(null,null,null,null,false,0)"),
    "PalettedContainerFactory": (
        r"(new PalettedContainerFactory\([^;]*?),Strategy\.createForBiomes\((\w+)\),(\w+),null\)",
        r"\1,\3,Strategy.createForNoiseBiomes(\2),null,Strategy.createForBiomes(\2),null)"),
    # 26.4 removed the default block argument (the one after the noise settings).
    "NoiseGeneratorSettings": (
        r"(new NoiseGeneratorSettings\((?:new NoiseSettings|NoiseSettings\.create)"
        r"\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\),)(?:Blocks\.STONE\.defaultBlockState\(\)|defaultBlock|block),",
        r"\1"),
    "Player.isHurt": (
        r"\b((?:d\.)?actor)\.isHurt\(\)",
        r"(\1.getHealth()>0&&\1.getHealth()<\1.getMaxHealth())"),
}

counts = dict.fromkeys(FIXES, 0)
for path in pathlib.Path("mods/horizon/src/test/java").rglob("*.java"):
    text = old = path.read_text()
    for name, (pattern, replacement) in FIXES.items():
        text, n = re.subn(pattern, replacement, text)
        counts[name] += n
    if text != old:
        path.write_text(text)
for name, n in counts.items():
    print(f"{name}: {n}")
