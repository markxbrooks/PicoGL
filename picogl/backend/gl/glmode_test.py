import sys
import importlib.util
import importlib.metadata

print("Python:", sys.executable)

for name in (
    "picogl",
    "picogl.backend",
    "picogl.backend.gl",
    "picogl.backend.gl.mode",
):
    try:
        spec = importlib.util.find_spec(name)
        print(f"\n{name}:")
        print("  spec:", spec)
        print("  origin:", spec.origin if spec else None)
        print("  locations:", spec.submodule_search_locations if spec else None)
    except (ImportError, ModuleNotFoundError, ValueError) as exc:
        print(f"\n{name}: ERROR: {exc}")

print("\nInstalled distributions:")
for dist in importlib.metadata.distributions():
    if "picogl" in (dist.metadata.get("Name") or "").lower():
        print(dist.metadata.get("Name"), dist.version)
        print(dist.locate_file(""))