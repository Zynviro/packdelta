# Instance inputs — tested only on synthetic data

Pass the two instance directories to the CLI. Each must contain exactly one of `mods/`, `minecraft/mods/` or `.minecraft/mods/`. Select a copied individual profile, not the launcher's global profiles directory. Each side is resolved separately.

| Input | Runtime evidence read when present |
| --- | --- |
| Prism | Instance-root `mmc-pack.json` components with UID `net.minecraft` or `net.fabricmc.fabric-loader` and explicit version |
| CurseForge | Instance-root `minecraftinstance.json`: `gameVersion`, and `baseModLoader.name` beginning with `fabric-` |
| Modrinth App | Direct game folder works. A colocated `modrinth.index.json` supplies declared `dependencies.minecraft` and `dependencies.fabric-loader` if present. This index is documented for exports; an ordinary installation may lack it. The global app database is not inspected. |
| Vanilla launcher | Game folder with mods. Read a unique matching entry in `launcher_profiles.json` with a standard Fabric `lastVersionId`. Custom game directories can be passed directly; PackDelta does not follow external paths or search global installations. |

Sources: [Prism game paths](https://github.com/PrismLauncher/PrismLauncher/blob/develop/launcher/minecraft/MinecraftInstance.cpp), [component and CurseForge fields documented by another importer](https://github.com/horizon-rust/horizon/blob/main/docs/modpacks.md), [Modrinth export specification](https://support.modrinth.com/en/articles/8802351-modrinth-modpack-format-mrpack), [Fabric's vanilla profile generator](https://github.com/FabricMC/fabric-meta).

A metadata file over 1 MiB, an unreadable file, an unfamiliar schema or conflicting values leave missing runtime context unknown. Java is never inferred. For copied profiles with stale launcher declarations, supply the actual values, for example `--old-minecraft 1.21.1 --new-minecraft 1.21.1 --old-loader 0.16.10 --new-loader 0.16.11 --old-java 21 --new-java 21`. No launcher installation or user account is required to run the fixture tests.

Interview exercise: two vanilla profiles point to the same game directory. Which version wins? Neither; supply flags. If an explicit Loader flag disagrees with the manifest, which wins? The flag.
