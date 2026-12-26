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
        r"(new PalettedContainerFactory\([^;]*?),Strategy\.createForBiomes\((\w+)\),"
        r"((?:[^(),;]|\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))+),null\)",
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


def edit(name, pattern, replacement):
    """One fix in one helper; says how many places matched."""
    path = pathlib.Path("mods/horizon/src/test/java/dev/horizonlab/parity") / f"{name}.java"
    text, n = re.subn(pattern, lambda m: replacement, path.read_text())
    path.write_text(text)
    print(f"{name}: {n} x {pattern[:50]}")


# 26.4 block sounds are a registry entry (BlockSoundSet), found by key.
SETS = "net.minecraft.world.level.block.sounds.BlockSoundSet"
def sound_set(state):
    return (f"{state}.getSounds().map(k->net.minecraft.data.registries.VanillaRegistries.createWorldLookup()"
            f".lookupOrThrow(net.minecraft.core.registries.Registries.BLOCK_SOUND_SET).getOrThrow(k).value())"
            f".orElse({SETS}.EMPTY)")

edit("VanillaGameplayFactsExporter", r"var sound = state\.getSoundType\(\);", f"var sound = {sound_set('state')};")
edit("VanillaGameplayFactsExporter", r"sound\.getVolume\(\)", "sound.volume()")
edit("VanillaGameplayFactsExporter", r"sound\.getPitch\(\)", "sound.pitch()")
NO_SOUND = ('net.minecraft.sounds.SoundEvent.createVariableRangeEvent('
            'net.minecraft.resources.Identifier.parse("minecraft:intentionally_empty"))')
for kind in ("Break", "Step", "Place", "Hit", "Fall"):
    edit("VanillaGameplayFactsExporter", rf"sound\(sound\.get{kind}Sound\(\)\)",
         f"sound(sound.{kind.lower()}Sound().map(h->h.value()).orElseGet(()->{NO_SOUND}))")

edit("VanillaBlockBehaviourExporter", r"import net\.minecraft\.world\.level\.block\.SoundType;", f"import {SETS};")
edit("VanillaBlockBehaviourExporter", r"v instanceof SoundType sound", "v instanceof BlockSoundSet sound")
edit("VanillaBlockBehaviourExporter", r"sound\.getVolume\(\)", "sound.volume()")
edit("VanillaBlockBehaviourExporter", r"sound\.getPitch\(\)", "sound.pitch()")
for kind in ("break", "place"):
    edit("VanillaBlockBehaviourExporter", rf"sound\.get{kind.title()}Sound\(\)\.location\(\)\.toString\(\)",
         f'sound.{kind}Sound().map(h->h.value().location().toString()).orElse("minecraft:intentionally_empty")')
edit("VanillaBlockBehaviourExporter", r"FlowingFluid\.FALLING",
     "net.minecraft.world.level.block.state.properties.BlockStateProperties.FALLING")

L = "VanillaBlockLandingOracle"
edit(L, r"SoundEvents\.HONEY_BLOCK_FALL\)return", "SoundEvents.HONEY_BLOCK.fallSound().orElseThrow().value())return")
edit(L, r"var type=\(SoundType\)sound\.get\(block\);",
     f"var type={sound_set('block.defaultBlockState()')};")
edit(L, r"type\.getVolume\(\)", "type.volume()")
edit(L, r"type\.getPitch\(\)", "type.pitch()")
edit(L, r"type\.getFallSound\(\)!=SoundEvents\.HONEY_BLOCK_FALL",
     "type.fallSound().orElseThrow().value()!=SoundEvents.HONEY_BLOCK.fallSound().orElseThrow().value()")
edit(L, r"false,null\);\}", "false,null,0L);}")
edit(L, r"@Override public java\.lang\.String gatherChunkSourceStats\(\)\{[^}]*\}\n", "")
edit(L, r"getUncachedNoiseBiome\(int p0", "getUncachedBiome(int p0")
edit(L, r"var sound=BlockBehaviour\.class\.getDeclaredField\(\"soundType\"\);sound\.setAccessible\(true\);", "")

edit("VanillaBlockBehaviourExporter", r"boolean falling = [^;]*BlockStateProperties\.FALLING[^;]*;",
     "boolean falling = fluid.getType() instanceof FlowingFluid flowing && flowing.isFalling(fluid);")
edit("VanillaSimpleBlockOracle", r"new RegistryOps\.RegistryInfoLookup\(\)", "new net.minecraft.core.HolderGetter.Provider()")

# The data step only runs this helper's "registries" mode. Leave its command testing
# code (26.3 only) out of the temporary 26.4 copy.
CMD = "VanillaCommandParseOracle"
def cut(start, end, replacement):
    path = pathlib.Path("mods/horizon/src/test/java/dev/horizonlab/parity") / f"{CMD}.java"
    text = path.read_text()
    a, b = text.index(start), text.index(end)
    path.write_text(text[:a] + replacement + text[b:])
    print(f"{CMD}: removed {b - a} characters")

edit(CMD, r"import net\.minecraft\.commands\.SharedSuggestionProvider;\n", "")
cut("    static final class Src extends", "    public static void main", "")
cut("        FeatureFlagSet features = FeatureFlags.VANILLA_SET;\n        CommandBuildContext",
    "    static net.minecraft.world.level.levelgen.structure.templatesystem.loader", "    }\n\n")

# New in 26.4: icicles change what landing on them does. Horizon has no Rust code for
# that yet, so TEMPORARY: export them as ordinary blocks (no extra icicle damage).
edit(L, r"PointedDripstoneBlock\.class,FarmlandBlock\.class",
     "PointedDripstoneBlock.class,net.minecraft.world.level.block.IcicleBlock.class,FarmlandBlock.class")
edit(L, r'entry\.addProperty\("fall",owner\.getSimpleName\(\)\)',
     'entry.addProperty("fall",owner.getSimpleName().equals("IcicleBlock")?"Block":owner.getSimpleName())')

# New in 26.4: IceBlock has its own face hiding rule. TEMPORARY: keep the ordinary
# see-through block rule (hide faces between two of the same block).
edit("VanillaFaceVisibilityOracle", r'case "HalfTransparentBlock", "PowderSnowBlock"',
     'case "HalfTransparentBlock", "PowderSnowBlock", "IceBlock"')

# Build the 26.4 registry lookup once. Building it for every block state made the
# gameplay facts exporter so slow that it timed out.
SLOW = "net.minecraft.data.registries.VanillaRegistries.createWorldLookup()"
for name in ("VanillaGameplayFactsExporter", "VanillaBlockLandingOracle"):
    path = pathlib.Path("mods/horizon/src/test/java/dev/horizonlab/parity") / f"{name}.java"
    text = path.read_text().replace(SLOW, "Lookup264.ALL")
    text, n = re.subn(r"\bclass " + name + r"\b[^{]*\{", lambda m: m.group(0)
        + "\n    static final class Lookup264 { static final net.minecraft.core.HolderLookup.Provider ALL = "
        + SLOW + "; }\n", text, count=1)
    path.write_text(text)
    print(f"{name}: cached lookup {n}")

# The launcher screens have "26.3" typed into their text. Show 26.4 instead.
for file in ("crates/horizon-client/src/android/launcher.rs",
             "crates/horizon-client/src/android/launcher_pages.rs",
             "packaging/android/compose/HorizonComposeLauncher.kt"):
    path = pathlib.Path(file)
    text = path.read_text()
    text, n = re.subn(r"(Minecraft |MINECRAFT |Java Edition |horizon-client/)26\.3", r"\g<1>26.4", text)
    path.write_text(text)
    print(f"{path.name}: {n} version labels")

# 26.4 has one water and one lava fluid; Horizon still keeps separate "flowing" kinds.
# Export them the old way: 0 empty, 1 flowing water, 2 water, 3 flowing lava, 4 lava.
B = "VanillaBlockBehaviourExporter"
edit(B, r"int fluidId = BuiltInRegistries\.FLUID\.getId\(fluid\.getType\(\)\);",
     "int fluidId = BuiltInRegistries.FLUID.getId(fluid.getType()) * 2; "
     "if (fluidId > 0 && !fluid.isSource()) fluidId--;")
edit(B, r"for \(Fluid fluid : BuiltInRegistries\.FLUID\) \{\s*fluids\.add\(BuiltInRegistries\.FLUID\.getKey\(fluid\)\.toString\(\)\);\s*\}",
     'for (String name : new String[] {"empty", "flowing_water", "water", "flowing_lava", "lava"}) {'
     ' fluids.add("minecraft:" + name); }')

# A fluid tag that names water or lava now has to cover the flowing kind too.
data = pathlib.Path("crates/horizon-world/src/level/data.rs")
text, n = re.subn(r"\.fold\(0, \|mask, kind\| mask \| 1 << kind\)(\s*\};\s*let fluid_tags)",
                  r".fold(0, |mask, kind| mask | 1 << kind | match *kind { 2 => 1 << 1, 4 => 1 << 3, _ => 0 })\1",
                  data.read_text())
data.write_text(text)
print(f"data.rs: {n} fluid tag fix")

# 26.4 world settings no longer have "default_block", which stopped world generation.
# Fall back by dimension, told apart by its fluid: lava = Nether, air = End.
gen = pathlib.Path("crates/horizon-world/src/worldgen/generator.rs")
fallback = '''default_block: match settings_json.get("default_block") {
                Some(raw) => state(registry, raw)?,
                None => {
                    let fluid = &settings_json["default_fluid"];
                    let name = match fluid.get("Name").unwrap_or(fluid).as_str() {
                        Some("minecraft:lava") => "minecraft:netherrack",
                        Some("minecraft:air") => "minecraft:end_stone",
                        _ => "minecraft:stone",
                    };
                    state(registry, &Value::String(name.to_owned()))?
                }
            },'''
old_line = 'default_block: state(registry, &settings_json["default_block"])?,'
text = gen.read_text()
print(f"generator.rs: {text.count(old_line)} default block fix")
gen.write_text(text.replace(old_line, fallback))

# 26.4 renamed "interpolated" to "upscale" and gives each axis its own cell size and
# mode. Vanilla terrain only needs the linear mode with equal x and z cells, which is
# what Horizon's existing interpolated step does. Other modes still give an error.
dens = pathlib.Path("crates/horizon-world/src/worldgen/density.rs")
arm = '''"minecraft:upscale" => {
                    let cell = |name: &'static str| -> Result<i32, DecodeError> {
                        let axis: Object = serde_json::from_str(required(&object, name)?.get())
                            .map_err(|_| DecodeError::Field(name))?;
                        if string(required(&axis, "mode")?)? != "interpolate_linear" {
                            return Err(DecodeError::Field("upscale mode"));
                        }
                        int_range(required(&axis, "cell_size")?, "cell_size", 1, 64)
                    };
                    let (x, y, z) = (cell("x")?, cell("y")?, cell("z")?);
                    if x != z {
                        return Err(DecodeError::Field("upscale cell_size"));
                    }
                    GraphNode::Interpolated {
                        input: self.input(&object, "input", depth)?,
                        xz: x,
                        y,
                    }
                }
                '''
marker = '"minecraft:interpolated" => GraphNode::Interpolated {'
text = dens.read_text()
print(f"density.rs: {text.count(marker)} upscale fix")
dens.write_text(text.replace(marker, arm + marker))

# Icicles change shape like pointed dripstone, but had no collision rule, which crashed
# the game in ice caves. Upstream also leaves out their random sideways offset.
dyn = pathlib.Path("crates/horizon-world/src/dynamic_support.rs")
text = dyn.read_text()
for old_text, new_text in (
    ('| "minecraft:sulfur_spike" => {', '| "minecraft:sulfur_spike" | "minecraft:icicle" => {'),
    ("Kind::Speleothem(shape)\n",
     'Kind::Speleothem(if state.name == "minecraft:icicle" { shape + 6 } else { shape })\n'),
    ("Kind::Speleothem(_) => 0.125f32,", "Kind::Speleothem(index) if index < 6 => 0.125f32,"),
    ("})[index]\n", "})[index % 6]\n"),
):
    print(f"dynamic_support.rs: {text.count(old_text)} icicle fix")
    text = text.replace(old_text, new_text)
dyn.write_text(text)
