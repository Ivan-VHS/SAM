import fs from "node:fs";
import path from "node:path";
import http from "node:http";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";
import pixelmatch from "pixelmatch";
import { PNG } from "pngjs";

const ROUTES = [
  "/site/index.html",
  "/control-center/index.html",
  "/ui/index.html",
  "/mini-apps/index.html"
];
const VIEWPORTS = [
  { name: "desktop", width: 1440, height: 1000 },
  { name: "desktop-16x9", width: 1920, height: 1080 },
  { name: "compact-16x9", width: 1366, height: 768 },
  { name: "tablet", width: 768, height: 1024 },
  { name: "mobile", width: 390, height: 844 },
  {
    name: "8k-uhd",
    width: 2560,
    height: 1440,
    deviceScaleFactor: 3,
    fullPage: false,
    routes: ["/ui/index.html"]
  }
];
const LIMIT = Number(process.env.VISUAL_MAX_DIFF_RATIO || "0.003");
const ROOT = process.cwd();
const OUT = path.join(ROOT, "artifacts", "browser-visual-regression");
const HERE = path.dirname(fileURLToPath(import.meta.url));
const AXE = path.resolve(HERE, "../../node_modules/axe-core/axe.min.js");

function args() {
  const input = process.argv.slice(2);
  const read = (key) => {
    const index = input.indexOf(key);
    return index < 0 ? undefined : input[index + 1];
  };
  if (!read("--baseline") || !read("--candidate")) {
    throw new Error("Pass --baseline <dir> and --candidate <dir>.");
  }
  return {
    baseline: path.resolve(ROOT, read("--baseline")),
    candidate: path.resolve(ROOT, read("--candidate"))
  };
}

function serverFor(directory) {
  const root = path.resolve(directory);
  const types = {
    ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml",
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".woff2": "font/woff2", ".woff": "font/woff"
  };
  const server = http.createServer(async (request, response) => {
    let filename;
    try {
      const pathname = decodeURIComponent(new URL(request.url || "/", "http://localhost").pathname);
      filename = path.resolve(root, "." + pathname);
      if (filename !== root && !filename.startsWith(root + path.sep)) {
        response.writeHead(403).end("Forbidden");
        return;
      }
      let info = await fs.promises.stat(filename);
      if (info.isDirectory()) {
        filename = path.join(filename, "index.html");
        info = await fs.promises.stat(filename);
      }
      if (!info.isFile()) throw new Error("Not a file");
      response.writeHead(200, {
        "content-type": types[path.extname(filename).toLowerCase()] || "application/octet-stream",
        "cache-control": "no-store"
      });
      fs.createReadStream(filename).pipe(response);
    } catch {
      response.writeHead(404).end("Not found");
    }
  });
  return new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", () => {
      resolve({
        url: "http://127.0.0.1:" + server.address().port,
        close: () => new Promise((done) => server.close(done))
      });
    });
  });
}

function slug(value) {
  return value.replace(/^\/+|\/+$/g, "").replace(/[^a-z0-9]+/gi, "-") || "home";
}

async function capture(browser, origin, route, viewport, side) {
  const context = await browser.newContext({
    viewport: { width: viewport.width, height: viewport.height },
    deviceScaleFactor: viewport.deviceScaleFactor || 1, locale: "en-US", timezoneId: "UTC",
    reducedMotion: "reduce"
  });
  try {
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.route("**/*", (request) => {
      const host = new URL(request.request().url()).hostname;
      return host === "127.0.0.1" || host === "localhost"
        ? request.continue()
        : request.abort();
    });

    const response = await page.goto(origin + route, { waitUntil: "domcontentloaded", timeout: 30000 });
    if (!response || !response.ok()) throw new Error("Could not load " + route);
    await page.waitForLoadState("networkidle", { timeout: 6000 }).catch(() => {});
    await page.evaluate(async () => {
      await Promise.race([document.fonts?.ready || Promise.resolve(), new Promise((done) => setTimeout(done, 1500))]);
      const stride = Math.max(320, Math.floor(innerHeight * 0.7));
      for (let y = 0; y < document.documentElement.scrollHeight; y += stride) {
        scrollTo(0, y);
        await new Promise((done) => requestAnimationFrame(done));
      }
      scrollTo(0, 0);
      await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
    });
    await page.addStyleTag({
      content: "*,*::before,*::after{animation:none!important;transition:none!important;scroll-behavior:auto!important;caret-color:transparent!important}"
    });
    await page.waitForTimeout(150);

    const metrics = await page.evaluate(() => {
      const width = Math.max(document.documentElement.scrollWidth, document.body?.scrollWidth || 0);
      return { title: document.title, width, viewport: innerWidth, overflow: width > innerWidth + 1, deviceScaleFactor: window.devicePixelRatio };
    });

    await page.addScriptTag({ path: AXE });
    const violations = await page.evaluate(async () => {
      const result = await axe.run(document, {
        runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] }
      });
      return result.violations
        .filter((item) => item.impact === "critical" || item.impact === "serious")
        .flatMap((item) => item.nodes.map((node) => item.id + "|" + node.target.join(" ")))
        .sort();
    });

    const physicalScreenshot = {
      width: Math.round(viewport.width * metrics.deviceScaleFactor),
      height: Math.round(viewport.height * metrics.deviceScaleFactor),
      deviceScaleFactor: metrics.deviceScaleFactor
    };
    if (viewport.name === "8k-uhd" &&
        (physicalScreenshot.width !== 7680 || physicalScreenshot.height !== 4320)) {
      throw new Error("8K capture must produce a 7680x4320 physical screenshot.");
    }

    const screenshot = path.join(OUT, side + "-" + slug(route) + "-" + viewport.name + ".png");
    await page.screenshot({
      path: screenshot,
      fullPage: viewport.fullPage !== false,
      animations: "disabled"
    });

    const descriptor = fs.openSync(screenshot, "r");
    const imageHeader = Buffer.alloc(24);
    try {
      fs.readSync(descriptor, imageHeader, 0, imageHeader.length, 0);
    } finally {
      fs.closeSync(descriptor);
    }
    if (imageHeader.toString("ascii", 12, 16) !== "IHDR") {
      throw new Error("Screenshot is not a valid PNG image.");
    }
    const actualScreenshot = {
      width: imageHeader.readUInt32BE(16),
      height: imageHeader.readUInt32BE(20),
      deviceScaleFactor: metrics.deviceScaleFactor
    };
    if (actualScreenshot.width !== physicalScreenshot.width ||
        actualScreenshot.height !== physicalScreenshot.height) {
      throw new Error("Screenshot pixel dimensions do not match the browser viewport and DPR.");
    }
    if (viewport.name === "8k-uhd" &&
        (actualScreenshot.width !== 7680 || actualScreenshot.height !== 4320)) {
      throw new Error("Saved 8K screenshot is not exactly 7680x4320 pixels.");
    }

    return {
      screenshot,
      physicalScreenshot: actualScreenshot,
      title: metrics.title,
      overflow: metrics.overflow,
      violations,
      errors
    };
  } finally {
    await context.close();
  }
}

function compare(beforePath, afterPath, diffPath) {
  const before = PNG.sync.read(fs.readFileSync(beforePath));
  const after = PNG.sync.read(fs.readFileSync(afterPath));
  if (before.width !== after.width || before.height !== after.height) {
    return { dimensionsChanged: true, changedRatio: 1, changedPixels: null };
  }
  const diff = new PNG({ width: before.width, height: before.height });
  const changedPixels = pixelmatch(before.data, after.data, diff.data, before.width, before.height, {
    threshold: 0.12, includeAA: false, alpha: 0.65
  });
  fs.writeFileSync(diffPath, PNG.sync.write(diff));
  return {
    dimensionsChanged: false,
    changedPixels,
    changedRatio: changedPixels / (before.width * before.height)
  };
}

async function main() {
  const refs = args();
  fs.mkdirSync(OUT, { recursive: true });
  if (!fs.existsSync(AXE)) throw new Error("axe-core is missing: " + AXE);
  const beforeServer = await serverFor(refs.baseline);
  const afterServer = await serverFor(refs.candidate);
  const browser = await chromium.launch({ headless: true });
  const checks = [];
  try {
    for (const route of ROUTES) {
      for (const viewport of VIEWPORTS) {
        if (viewport.routes && !viewport.routes.includes(route)) continue;
        const item = { route, viewport: viewport.name, passed: false };
        try {
          const before = await capture(browser, beforeServer.url, route, viewport, "baseline");
          const after = await capture(browser, afterServer.url, route, viewport, "candidate");
          const diff = compare(
            before.screenshot, after.screenshot,
            path.join(OUT, "diff-" + slug(route) + "-" + viewport.name + ".png")
          );
          const oldViolations = new Set(before.violations);
          const newViolations = after.violations.filter((entry) => !oldViolations.has(entry));
          const oldErrors = new Set(before.errors);
          const newErrors = after.errors.filter((entry) => !oldErrors.has(entry));
          const newOverflow = after.overflow && !before.overflow;
          const changed = diff.dimensionsChanged || diff.changedRatio > LIMIT;
          item.passed = !changed && !newViolations.length && !newErrors.length && !newOverflow;
          Object.assign(item, {
            title: after.title, physicalScreenshot: after.physicalScreenshot, diff, maxDiffRatio: LIMIT,
            baselineSeriousOrCriticalA11yFindings: before.violations.length,
            candidateSeriousOrCriticalA11yFindings: after.violations.length,
            newA11yFindings: newViolations, newRuntimeErrors: newErrors,
            baselineHorizontalOverflow: before.overflow,
            candidateHorizontalOverflow: after.overflow
          });
        } catch (error) {
          item.error = error.message;
        }
        checks.push(item);
        process.stdout.write(
          (item.passed ? "PASS " : "FAIL ") + route + " [" + viewport.name + "]" +
          (item.diff ? " · diff " + (item.diff.changedRatio * 100).toFixed(3) + "%" : "") + "\n"
        );
      }
    }
  } finally {
    await browser.close();
    await Promise.all([beforeServer.close(), afterServer.close()]);
  }

  const failed = checks.filter((item) => !item.passed);
  const report = {
    schemaVersion: 1, generatedAt: new Date().toISOString(),
    browser: "Chromium / Playwright 1.66.1",
    baseline: refs.baseline, candidate: refs.candidate,
    routes: ROUTES, viewports: VIEWPORTS, maxDiffRatio: LIMIT,
    passed: failed.length === 0, checks
  };
  fs.writeFileSync(path.join(OUT, "report.json"), JSON.stringify(report, null, 2) + "\n");
  process.stdout.write("\nBrowser visual regression: " + (failed.length ? "FAIL" : "PASS") +
    " — " + (checks.length - failed.length) + "/" + checks.length + " viewports passed.\n");
  if (failed.length) process.exitCode = 1;
}

main().catch((error) => {
  process.stderr.write("Browser visual regression could not complete: " + error.stack + "\n");
  process.exitCode = 1;
});
