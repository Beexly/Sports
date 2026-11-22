"use strict";
/**
 * Cross-platform mobile unit-test runner.
 * Compiles tsconfig.build.json into buildDir (OS temp or /tmp/gsebuild) using
 * TypeScript (apps/mobile -> monorepo root -> /opt/gsetools), failing loudly on
 * any compiler diagnostic, then runs `node --test --test-concurrency=1 tests/*.test.js`.
 */

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const MOBILE_ROOT = path.resolve(__dirname, "..");
const REPO_ROOT = path.resolve(MOBILE_ROOT, "..", "..");
const BUILD_DIR =
  process.env.GSE_MOBILE_BUILD_DIR ||
  (process.platform === "win32"
    ? path.join(os.tmpdir(), "gsebuild")
    : "/tmp/gsebuild");

function resolveTypeScript() {
  const candidates = [
    path.join(MOBILE_ROOT, "node_modules", "typescript"),
    path.join(REPO_ROOT, "node_modules", "typescript"),
    "/opt/gsetools/node_modules/typescript",
  ];
  for (const modPath of candidates) {
    if (fs.existsSync(modPath)) {
      return require(modPath);
    }
  }
  throw new Error(
    `typescript compiler not found in: ${candidates.join(", ")}`,
  );
}

function compileBuild() {
  const ts = resolveTypeScript();
  const tsconfigPath = path.join(MOBILE_ROOT, "tsconfig.build.json");
  const readRes = ts.readConfigFile(tsconfigPath, ts.sys.readFile);
  if (readRes.error) {
    throw new Error(ts.flattenDiagnosticMessageText(readRes.error.messageText, "\n"));
  }
  const major = Number(String(ts.versionMajorMinor || "0").split(".")[0]);
  const rawConfig = JSON.parse(JSON.stringify(readRes.config));
  if (major < 6 && rawConfig.compilerOptions && "ignoreDeprecations" in rawConfig.compilerOptions) {
    // tsconfig.build.json declares 6.0 for Expo SDK 57; root workspace TypeScript is 5.9.x.
    delete rawConfig.compilerOptions.ignoreDeprecations;
  }
  const parsed = ts.parseJsonConfigFileContent(rawConfig, ts.sys, MOBILE_ROOT);
  if (parsed.errors && parsed.errors.length > 0) {
    const msgs = parsed.errors.map((d) => ts.flattenDiagnosticMessageText(d.messageText, "\n"));
    throw new Error(`tsconfig parse failed:\n${msgs.join("\n")}`);
  }
  const hasMobileDeps = fs.existsSync(path.join(MOBILE_ROOT, "node_modules", "expo-haptics"));
  const nativeWrapperBasenames = new Set([
    "async-storage-adapter.ts",
    "queue-storage.ts",
    "haptics.ts",
  ]);
  const targetFiles = hasMobileDeps
    ? parsed.fileNames
    : parsed.fileNames.filter((f) => !nativeWrapperBasenames.has(path.basename(f)));
  parsed.options.outDir = BUILD_DIR;
  fs.mkdirSync(BUILD_DIR, { recursive: true });
  const program = ts.createProgram(targetFiles, parsed.options);
  const emitRes = program.emit();
  const allDiags = ts.getPreEmitDiagnostics(program).concat(emitRes.diagnostics);
  if (allDiags.length > 0) {
    const formatted = ts.formatDiagnosticsWithColorAndContext(allDiags, {
      getCurrentDirectory: () => MOBILE_ROOT,
      getCanonicalFileName: (f) => f,
      getNewLine: () => "\n",
    });
    process.stderr.write(formatted + "\n");
    process.exit(1);
  }
}

function main() {
  compileBuild();
  const testsDir = path.join(MOBILE_ROOT, "tests");
  const testFiles = fs
    .readdirSync(testsDir)
    .filter((f) => f.endsWith(".test.js"))
    .sort()
    .map((f) => path.join(testsDir, f));
  if (testFiles.length === 0) {
    process.stderr.write("No mobile *.test.js files found.\n");
    process.exit(1);
  }
  const res = spawnSync(
    process.execPath,
    ["--test", "--test-concurrency=1", ...testFiles],
    {
      cwd: MOBILE_ROOT,
      stdio: "inherit",
      env: { ...process.env, GSE_MOBILE_BUILD_DIR: BUILD_DIR },
    },
  );
  process.exit(res.status ?? 1);
}

main();
