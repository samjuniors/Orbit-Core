"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { spawn, spawnSync } = require("node:child_process");

const MIN_PYTHON_MINOR = 10;
const MAX_PYTHON_MINOR = 13;
const PYTHON_PROBE = "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')";

function parseVersion(value) {
  const match = String(value || "").trim().match(/^(\d+)\.(\d+)(?:\.\d+)?$/m);
  if (!match) return null;
  return { major: Number(match[1]), minor: Number(match[2]) };
}

function isWindowsAppsPath(value) {
  return /(?:^|[\\/])WindowsApps(?:[\\/]|$)/i.test(String(value || ""));
}

function parseWindowsLauncherPaths(output) {
  const found = [];
  for (const line of String(output || "").split(/\r?\n/)) {
    const match = line.match(/([A-Za-z]:\\.*?python\.exe)\s*$/i);
    if (match) found.push(match[1].trim().replace(/^"|"$/g, ""));
  }
  return found;
}

function probePython(executable, options = {}) {
  const platform = options.platform || process.platform;
  const run = options.spawnSync || spawnSync;
  const env = options.env || process.env;
  if (!executable || (platform === "win32" &&
      (isWindowsAppsPath(executable) || /[\\/]pythonw\.exe$/i.test(executable)))) return null;
  const result = run(executable, ["-c", PYTHON_PROBE], {
    encoding: "utf8",
    timeout: 5000,
    windowsHide: true,
    env,
  });
  if (!result || result.error || result.status !== 0) return null;
  const version = parseVersion(result.stdout);
  if (!version || version.major !== 3 ||
      version.minor < MIN_PYTHON_MINOR || version.minor > MAX_PYTHON_MINOR) return null;
  return { executable, version };
}

function addUnique(target, seen, value, platform) {
  if (typeof value !== "string") return;
  const candidate = value.trim().replace(/^"|"$/g, "");
  if (!candidate || (platform === "win32" && isWindowsAppsPath(candidate))) return;
  const key = platform === "win32" ? path.win32.normalize(candidate).toLowerCase() : candidate;
  if (!seen.has(key)) {
    seen.add(key);
    target.push(candidate);
  }
}

function windowsCandidates(options = {}) {
  const env = options.env || process.env;
  const run = options.spawnSync || spawnSync;
  const fileSystem = options.fs || fs;
  const candidates = [];
  const seen = new Set();
  const runOptions = { encoding: "utf8", timeout: 5000, windowsHide: true, env };

  const launcher = run("py", ["-0p"], runOptions);
  if (launcher && launcher.status === 0) {
    for (const candidate of parseWindowsLauncherPaths(launcher.stdout)) {
      addUnique(candidates, seen, candidate, "win32");
    }
  }

  for (const key of [
    "HKCU\\Software\\Python\\PythonCore",
    "HKLM\\Software\\Python\\PythonCore",
    "HKLM\\Software\\WOW6432Node\\Python\\PythonCore",
  ]) {
    const result = run("reg.exe", ["query", key, "/s", "/v", "ExecutablePath"], runOptions);
    if (result && result.status === 0) {
      for (const line of String(result.stdout || "").split(/\r?\n/)) {
        const match = line.match(/\bExecutablePath\s+REG_SZ\s+(.+)$/i);
        if (match) addUnique(candidates, seen, match[1], "win32");
      }
    }
  }

  for (const minor of [13, 12, 11, 10]) {
    const version = `3.${minor}`;
    const tag = `Python3${minor}`;
    const roots = [
      env.LOCALAPPDATA && path.win32.join(env.LOCALAPPDATA, "Programs", "Python", tag),
      env.LOCALAPPDATA && path.win32.join(env.LOCALAPPDATA, "Python", `pythoncore-${version}-64`),
      env.LOCALAPPDATA && path.win32.join(env.LOCALAPPDATA, "Python", `pythoncore-${version}-32`),
      env.ProgramFiles && path.win32.join(env.ProgramFiles, tag),
      env["ProgramFiles(x86)"] && path.win32.join(env["ProgramFiles(x86)"], tag),
      path.win32.join("C:\\", tag),
    ];
    for (const root of roots) {
      if (root) addUnique(candidates, seen, path.win32.join(root, "python.exe"), "win32");
    }
    for (const uvRoot of [
      env.APPDATA && path.win32.join(env.APPDATA, "uv", "python"),
      env.LOCALAPPDATA && path.win32.join(env.LOCALAPPDATA, "uv", "python"),
    ]) {
      if (!uvRoot) continue;
      try {
        for (const entry of fileSystem.readdirSync(uvRoot)) {
          if (entry.toLowerCase().startsWith(`cpython-${version}.`)) {
            addUnique(candidates, seen, path.win32.join(uvRoot, entry, "python.exe"), "win32");
          }
        }
      } catch (_) {
        // Optional discovery location.
      }
    }
  }

  const where = run("where.exe", ["python.exe"], runOptions);
  if (where && where.status === 0) {
    for (const candidate of String(where.stdout || "").split(/\r?\n/)) {
      addUnique(candidates, seen, candidate, "win32");
    }
  }
  return candidates;
}

function resolvePython(options = {}) {
  const platform = options.platform || process.platform;
  const env = options.env || process.env;
  const run = options.spawnSync || spawnSync;
  const fileSystem = options.fs || fs;

  if (env.ORBIT_PYTHON && String(env.ORBIT_PYTHON).trim()) {
    const override = String(env.ORBIT_PYTHON).trim().replace(/^"|"$/g, "");
    let candidates = [override];
    if (platform === "win32" && !path.win32.isAbsolute(override)) {
      const hasPathSeparator = override.includes("/") || override.includes("\\") || /^[A-Za-z]:/.test(override);
      if (hasPathSeparator) {
        candidates = [path.win32.resolve(options.cwd || process.cwd(), override)];
      } else {
        const where = run("where.exe", [override], {
          encoding: "utf8", timeout: 5000, windowsHide: true, env,
        });
        candidates = where && where.status === 0
          ? String(where.stdout || "").split(/\r?\n/).filter(Boolean)
          : [];
      }
    }
    for (const candidate of candidates) {
      const valid = probePython(candidate, { platform, env, spawnSync: run });
      if (valid) return valid;
    }
    return null;
  }

  let candidates;
  if (platform === "win32") {
    candidates = windowsCandidates({ env, spawnSync: run, fs: fileSystem });
  } else {
    candidates = ["python3.13", "python3.12", "python3.11", "python3.10", "python3", "python"];
  }
  const valid = [];
  for (const candidate of candidates) {
    const result = probePython(candidate, { platform, env, spawnSync: run });
    if (result) valid.push(result);
  }
  valid.sort((a, b) => b.version.minor - a.version.minor);
  return valid[0] || null;
}

function launch() {
  const resolved = resolvePython();
  if (!resolved) {
    process.stderr.write(
      "Orbit Core: no supported Python 3.10–3.13 runtime was found. Install a supported Python runtime, or set ORBIT_PYTHON to its executable path. The Microsoft Store python.exe alias is not a runtime.\n",
    );
    process.exitCode = 1;
    return;
  }
  const script = process.argv[2] || path.join(__dirname, "orbit_mcp.py");
  const child = spawn(resolved.executable, [script], {
    stdio: "inherit",
    env: process.env,
    windowsHide: true,
  });
  child.once("error", (error) => {
    process.stderr.write(`Orbit Core: unable to start ${resolved.executable}: ${error.message}\n`);
    process.exitCode = 1;
  });
  child.once("exit", (code) => {
    process.exitCode = code == null ? 1 : code;
  });
  for (const signal of ["SIGINT", "SIGTERM"]) {
    process.on(signal, () => {
      if (!child.killed) child.kill(signal);
    });
  }
  if (process.platform !== "win32") {
    process.on("SIGHUP", () => {
      if (!child.killed) child.kill("SIGHUP");
    });
  }
}

if (require.main === module) launch();

module.exports = {
  isWindowsAppsPath,
  parseVersion,
  parseWindowsLauncherPaths,
  probePython,
  resolvePython,
  windowsCandidates,
};