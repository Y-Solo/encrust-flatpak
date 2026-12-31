# Encrust Flatpak — dépôt personnel, mise à jour automatique

Ce dépôt empaquette **Encrust** (`vvvlladimir/Encrust`, AGPL-3.0), slicer
résine MSLA/SLA open source, en **Flatpak** à partir du **`.deb` officiel** et
de l'extension **`.mcpb` officielle** (serveur MCP) publiés sur GitHub
Releases, et le publie comme dépôt Flatpak personnel signé sur GitHub Pages.

Il n'est **pas officiel** et n'est **pas publié sur Flathub**.

## Pourquoi ce dépôt existe

- Encrust n'a pas de Flatpak officiel (seulement AppImage, `.deb`, `.tar.gz`,
  Windows, macOS, web).
- Le Flatpak embarque **l'app + le CLI + le serveur MCP officiel** dans le même
  paquet : `encrust-gui`, `encrust` et `encrust-mcp`.
- Objectif : installation `--user`, données confinées dans
  `~/.var/app/io.github.ysolo.Encrust/`, **mise à jour automatique via `uupd`**,
  et MCP **portable** (un seul identifiant d'app Flatpak, aucun chemin absolu).

## Installation

```bash
flatpak remote-add --user --if-not-exists encrust \
  https://y-solo.github.io/encrust-flatpak/encrust.flatpakrepo
flatpak install --user encrust io.github.ysolo.Encrust
```

Le Flatpak utilise `extra-data` : le `.deb` officiel (~35 Mo) et le `.mcpb`
officiel (~13 Mo) sont téléchargés depuis la release GitHub d'Encrust à
l'installation/mise à jour, avec URL, SHA-256 et taille épinglés.

## Utilisation

- Lancer **Encrust** depuis le menu des applications, ou
  `flatpak run io.github.ysolo.Encrust`.
- CLI : `flatpak run --user --command=encrust io.github.ysolo.Encrust --help`.
- Données / config / profils : `~/.var/app/io.github.ysolo.Encrust/`.
- Mise à jour manuelle : `flatpak update --user io.github.ysolo.Encrust`.

## MCP (portable) — Encrust + OpenCode

Le serveur MCP est le **serveur officiel `encrust-mcp`** (même dépôt/code que
l'app, `crates/encrust-mcp`, même version 0.12.0), embarqué dans le Flatpak.
Aucun binaire hôte à installer, aucun chemin absolu : seule l'identité
Flatpak compte.

### Depuis un client MCP sur l'hôte (Claude Desktop, Codex, OpenCode CLI…)

```bash
flatpak run --user --command=encrust-mcp io.github.ysolo.Encrust
```

(stdio, newline-delimited JSON-RPC MCP ; logs sur stderr.)

### Depuis OpenCode en Flatpak (V2 : `mcp.servers`)

Comme OpenCode tourne dans son propre sandbox Flatpak sans binaire `flatpak`,
on passe par le standard `flatpak-spawn --host` déjà autorisé pour OpenCode :

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "encrust": {
        "type": "local",
        "command": [
          "/usr/bin/flatpak-spawn",
          "--host",
          "/usr/bin/flatpak",
          "run",
          "--user",
          "--command=encrust-mcp",
          "io.github.ysolo.Encrust"
        ]
      }
    }
  }
}
```

- Config globale OpenCode Flatpak :
  `~/.var/app/io.github.ysolo.OpenCode/config/opencode/opencode.json`.
- En OpenCode V1, les serveurs étaient directement sous `mcp` :
  `"mcp": {"encrust": {...}}`.
- Le serveur MCP lance le moteur `encrust` embarqué dans le `.mcpb` ; il
  travaille sur les dossiers que le Flatpak Encrust voit (Documents,
  Téléchargements, Images, Bureau, Vidéos, `/run/media`). Les sorties doivent
  donc être écrites dans ces dossiers.
- Outils MCP : `list_profiles`, `inspect_model`, `start_job`, `use_recipe`,
  `set_pose`, `set_hollow`, `set_drains`, `set_supports`, `check`, `render`,
  `write_file`, `send_to_printer`, etc. Profil **Elegoo Saturn 3 Ultra**
  (`.goo`, marqué « Printed » sur encrust.app).

## Permissions du Flatpak

```yaml
finish-args:
  - --share=ipc
  - --socket=wayland
  - --socket=fallback-x11
  - --device=dri
  - --share=network
  - --filesystem=xdg-documents
  - --filesystem=xdg-download
  - --filesystem=xdg-pictures
  - --filesystem=xdg-desktop
  - --filesystem=xdg-videos
  - --filesystem=/run/media
```

- Pas de `--filesystem=home`, pas de `--talk-name=org.freedesktop.Flatpak` :
  seuls tes dossiers de modèles/fichiers + le réseau (découverte d'imprimante
  et envoi SDCP) sont accessibles.
- Vérifiable avec : `flatpak info --user --show-permissions io.github.ysolo.Encrust`.

## Mise à jour automatique

- Workflow GitHub Actions quotidien (`37 5 * * *` UTC) :
  `scripts/resolve-release.py` interroge `vvvlladimir/Encrust/releases/latest`,
  récupère version + URL/SHA-256/tailles des `.deb` et `.mcpb` `x86_64` et
  `aarch64` (digest des assets), met à jour manifeste/`VERSION`/metainfo, puis
  construit, signe GPG, déploie sur Pages et commit après succès.
- `uupd` fait `flatpak update --user` : l'app, le CLI **et le MCP** sont mis à
  jour ensemble (même version).
- Mise à jour manuelle : `flatpak update --user io.github.ysolo.Encrust`.

## Chaîne de confiance

| Élément | Qui le contrôle / ce qui est vérifié |
|---|---|
| Code applicatif | `.deb` et `.mcpb` officiels `vvvlladimir/Encrust` (GitHub Releases), URL + SHA-256 épinglés. |
| MCP | Serveur officiel `encrust-mcp` du dépôt Encrust, publié dans le `.mcpb` de la même release, signé `.minisig` par les auteurs. |
| Packaging | Fichiers de ce dépôt (`encrust*`, `apply_extra.sh`, desktop, metainfo, icône SVG du dépôt), construits par GitHub Actions. |
| Signature du dépôt | Clé GPG dédiée, privée uniquement dans les secrets Actions (`GPG_PRIVATE_KEY`, `GPG_KEY_ID`) ; publique dans `encrust.flatpakrepo`. |
| Hébergement | GitHub Pages (métadonnées + petit Flatpak) ; payloads téléchargés depuis GitHub Releases. |

## Réparer / revenir en arrière

1. **Relancer le workflow** : *Actions* → *Build and publish Encrust Flatpak*
   → *Run workflow* (`force` pour reconstruire à version égale).
2. **Revenir à une version antérieure** : `git log`, `git checkout <commit> -- io.github.ysolo.Encrust.yml io.github.ysolo.Encrust.metainfo.xml VERSION`, puis workflow avec `force` et commit.
3. **Vérifier en local** :
   ```bash
   flatpak run --user --command=encrust io.github.ysolo.Encrust --version
   flatpak run --user --command=encrust-mcp io.github.ysolo.Encrust
   ```
   (le second attend du JSON-RPC MCP sur stdin ; Ctrl-C pour quitter).
4. **Reconstruire en local** :
   ```bash
   flatpak-builder --user --force-clean --disable-rofiles-fuse --install \
     build-dir io.github.ysolo.Encrust.yml
   ```

## Désinstallation

```bash
flatpak uninstall --user --delete-data io.github.ysolo.Encrust
flatpak remote-delete --user encrust
```

## Notes de version

- Version épinglée actuelle : **0.12.0** (27 décembre 2026).
- Testé sur : Elegoo Saturn 3 Ultra (profil `.goo` marqué « Printed » côté Encrust).
