"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const launcher = require("../source/runtime/orbit-launcher.js");

test("parses Python Launcher paths including paths with spaces", () => {
  const output = [
    " -V:3.14 * C:\\Python314\\python.exe",
    " -V:3.12[-64]   C:\\Users\\A User\\AppData\\Local\\Python\\pythoncore-3.12-64\\python.exe",
    " -V:Astral\\CPython3.11.15 C:\\Users\\A User\\AppData\\Roaming\\uv\\python\\cpython-3.11.15-windows-x86_64-none\\python.exe",
    " -V:3.12w C:\\Python312\\pythonw.exe",
  ].join("\n");
  assert.deepEqual(launcher.parseWindowsLauncherPaths(output), [
    "C:\\Python314\\python.exe",
    "C:\\Users\\A User\\AppData\\Local\\Python\\pythoncore-3.12-64\\python.exe",
    "C:\\Users\\A User\\AppData\\Roaming\\uv\\python\\cpython-3.11.15-windows-x86_64-none\\python.exe",
  ]);
});

test("rejects Microsoft Store execution aliases before probing", () => {
  let called = false;
  const result = launcher.probePython(
    "C:\\Users\\A\\AppData\\Local\\Microsoft\\WindowsApps\\python.exe",
    { platform: "win32", spawnSync: () => { called = true; return { status: 0, stdout: "3.12" }; } },
  );
  assert.equal(result, null);
  assert.equal(called, false);
});

test("rejects pythonw because MCP requires a stdio-capable console runtime", () => {
  let called = false;
  const result = launcher.probePython("C:\\Python312\\pythonw.exe", {
    platform: "win32",
    spawnSync: () => { called = true; return { status: 0, stdout: "3.12" }; },
  });
  assert.equal(result, null);
  assert.equal(called, false);
});

test("selects the highest supported Windows runtime from launcher output", () => {
  const py314 = "C:\\Python314\\python.exe";
  const py312 = "C:\\Users\\A\\AppData\\Local\\Python\\pythoncore-3.12-64\\python.exe";
  const run = (command, args) => {
    if (command === "py") {
      return { status: 0, stdout: ` -V:3.14 ${py314}\n -V:3.12 ${py312}\n` };
    }
    if (command === "reg.exe") return { status: 1, stdout: "" };
    if (command === "where.exe") {
      return { status: 0, stdout: "C:\\Users\\A\\AppData\\Local\\Microsoft\\WindowsApps\\python.exe\n" };
    }
    if (command === py314) return { status: 0, stdout: "3.14\n" };
    if (command === py312) return { status: 0, stdout: "3.12\n" };
    return { status: 1, stdout: "" };
  };
  const result = launcher.resolvePython({
    platform: "win32",
    env: {},
    spawnSync: run,
    fs: { readdirSync: () => [] },
  });
  assert.equal(result.executable, py312);
  assert.deepEqual(result.version, { major: 3, minor: 12 });
});

test("invalid explicit Windows override fails closed without fallback", () => {
  const calls = [];
  const run = (command) => {
    calls.push(command);
    if (command === "C:\\Python314\\python.exe") return { status: 0, stdout: "3.14" };
    return { status: 1, stdout: "" };
  };
  const result = launcher.resolvePython({
    platform: "win32",
    env: { ORBIT_PYTHON: "C:\\Python314\\python.exe" },
    spawnSync: run,
  });
  assert.equal(result, null);
  assert.deepEqual(calls, ["C:\\Python314\\python.exe"]);
});

test("discovers a per-user Python install when py and registry are unavailable", () => {
  const target = "C:\\Users\\A\\AppData\\Local\\Python\\pythoncore-3.12-64\\python.exe";
  const run = (command) => {
    if (command === "py" || command === "reg.exe" || command === "where.exe") {
      return { status: 1, stdout: "" };
    }
    if (command === target) return { status: 0, stdout: "3.12" };
    return { status: 1, stdout: "" };
  };
  const result = launcher.resolvePython({
    platform: "win32",
    env: { LOCALAPPDATA: "C:\\Users\\A\\AppData\\Local" },
    spawnSync: run,
    fs: { readdirSync: () => [] },
  });
  assert.equal(result.executable, target);
});

test("discovers a registered Windows Python executable", () => {
  const target = "C:\\Program Files\\Python312\\python.exe";
  const run = (command, args) => {
    if (command === "py") return { status: 1, stdout: "" };
    if (command === "reg.exe") {
      return { status: 0, stdout: `HKEY_CURRENT_USER\\Software\\Python\\PythonCore\\3.12\\InstallPath\n    ExecutablePath    REG_SZ    ${target}\n` };
    }
    if (command === "where.exe") return { status: 1, stdout: "" };
    if (command === target) return { status: 0, stdout: "3.12" };
    return { status: 1, stdout: "" };
  };
  const result = launcher.resolvePython({
    platform: "win32",
    env: {},
    spawnSync: run,
    fs: { readdirSync: () => [] },
  });
  assert.equal(result.executable, target);
});

test("validates an explicit supported Windows override", () => {
  const target = "C:\\Python312\\python.exe";
  const result = launcher.resolvePython({
    platform: "win32",
    env: { ORBIT_PYTHON: target },
    spawnSync: (command) => command === target
      ? { status: 0, stdout: "3.12" }
      : { status: 1, stdout: "" },
  });
  assert.equal(result.executable, target);
});

test("resolves a relative Windows ORBIT_PYTHON path from the working directory", () => {
  const target = "C:\\repo\\.venv\\Scripts\\python.exe";
  const calls = [];
  const result = launcher.resolvePython({
    platform: "win32",
    cwd: "C:\\repo",
    env: { ORBIT_PYTHON: ".\\.venv\\Scripts\\python.exe" },
    spawnSync: (command) => {
      calls.push(command);
      return command === target
        ? { status: 0, stdout: "3.12" }
        : { status: 1, stdout: "" };
    },
  });
  assert.equal(result.executable, target);
  assert.deepEqual(calls, [target]);
});

test("selects the highest supported POSIX interpreter", () => {
  const run = (command) => {
    if (command === "python3.13") return { status: 0, stdout: "3.13" };
    if (command === "python3.12") return { status: 0, stdout: "3.12" };
    return { status: 1, stdout: "" };
  };
  const result = launcher.resolvePython({ platform: "linux", env: {}, spawnSync: run });
  assert.equal(result.executable, "python3.13");
  assert.deepEqual(result.version, { major: 3, minor: 13 });
});

test("returns no interpreter when no supported version exists", () => {
  const result = launcher.resolvePython({
    platform: "linux",
    env: {},
    spawnSync: () => ({ status: 1, stdout: "" }),
  });
  assert.equal(result, null);
});