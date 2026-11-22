"use strict";

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

function resolveBuildDir() {
  if (process.env.GSE_MOBILE_BUILD_DIR) {
    return process.env.GSE_MOBILE_BUILD_DIR;
  }
  if (fs.existsSync("/tmp/gsebuild/lib/trust.js")) {
    return "/tmp/gsebuild";
  }
  return path.join(os.tmpdir(), "gsebuild");
}

function requireBuild(relPath) {
  return require(path.join(resolveBuildDir(), relPath));
}

module.exports = { resolveBuildDir, requireBuild };
