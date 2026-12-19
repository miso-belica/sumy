/**
 * Installs the sumy wheel into a real Pyodide runtime and imports it.
 *
 * PEP 783 lets PyPI serve wheels for the PyEmscripten platform, and micropip installs them
 * straight from PyPI. sumy is pure Python, so its `py3-none-any` wheel is already the artifact
 * a browser needs -- what actually has to hold is that every dependency sumy declares *for
 * Emscripten* can be resolved and imported there. This checks exactly that, so a release
 * cannot silently stop being installable in the browser.
 *
 * Usage: node check-wheel.mjs [path/to/sumy-*.whl]
 */

import path from "node:path";
import process from "node:process";
import { loadPyodide } from "pyodide";

import { findWheel, mountWheel, runCheck } from "./wheel.mjs";

async function main() {
  const wheel = findWheel(process.argv[2]);
  const pyodide = await loadPyodide();
  const wheelUrl = mountWheel(pyodide, wheel);

  await pyodide.loadPackage("micropip");
  const micropip = pyodide.pyimport("micropip");
  await micropip.install(wheelUrl);

  const failures = pyodide.runPython(`
import importlib
import pkgutil

import sumy

# Every module, so a new one that imports a browser-skipped dependency at module level fails
# here. Only sumy_eval's command line is left out: it needs docopt-ng, which a browser skips.
failures = []
for module in pkgutil.walk_packages(sumy.__path__, "sumy."):
    name = module.name
    if name == "sumy.evaluation.__main__":
        continue
    try:
        importlib.import_module(name)
    except Exception as error:
        failures.append(f"{name}: {type(error).__name__}: {error}")

failures
`).toJs();

  if (failures.length) {
    throw new Error("Modules that do not import under Pyodide:\n  " + failures.join("\n  "));
  }

  console.log(`${path.basename(wheel)} installs and imports under Pyodide ${pyodide.version}.`);
}

await runCheck(main);
