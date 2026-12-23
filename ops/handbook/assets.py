"""Package the local diagram renderer and redistribution notices with the site."""

from pathlib import Path

from mkdocs.structure.files import File


def on_files(files, config):
    packages = Path(config.config_file_path).parent / "web/node_modules"
    assets = {
        "mermaid.min.js": "mermaid/dist/mermaid.min.js",
        "mermaid-license.txt": "mermaid/LICENSE",
        "mermaid-notices.txt": "mermaid/THIRD_PARTY_NOTICES",
        "inter-license.txt": "@fontsource-variable/inter/LICENSE",
    }
    for name, source in assets.items():
        path = packages / source
        if not path.is_file():
            raise FileNotFoundError(f"Missing {source}. Run npm ci --prefix web")
        files.append(File.generated(config, f"assets/{name}", abs_src_path=str(path)))
