"use client";

import type { Visualization } from "@/lib/types";
import { BlockDiagramSvg } from "@/components/diagrams/BlockDiagramSvg";
import { ConceptMapSvg } from "@/components/diagrams/ConceptMapSvg";

function ReactVizFrame({ title, reactCode }: { title: string; reactCode: string }) {
  // Strip markdown fences Claude may include around the code block
  let clean = (reactCode || "").trim();
  if (clean.startsWith("```")) {
    const lines = clean.split("\n");
    lines.shift(); // removes the ```<lang> line entirely
    if (lines[lines.length - 1].trim() === "```") lines.pop();
    clean = lines.join("\n").trim();
  }
  // Safety: if backend partially stripped fences and left a bare language identifier as the first line
  clean = clean.replace(/^(javascript|jsx|tsx|js)\n/, "");
  // Any import/export statements (including multi-line named imports, which a
  // line-based regex can't safely strip) are handled by Babel's AST-based
  // transform-modules-commonjs plugin below, then resolved via a `require` shim.

  // JSON-encode for safe HTML injection; prevent </script from terminating the tag
  const jsonSrc = JSON.stringify(clean).replace(/<\/script/gi, "<\\/script");

  const html = `<!DOCTYPE html>
<html>
<head>
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <script src="https://cdn.tailwindcss.com"></script>
  <script crossorigin src="https://unpkg.com/react@18/umd/react.production.min.js"></script>
  <script crossorigin src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>
  <script crossorigin src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
  <style>
    body { margin:0; background:transparent; font-family:sans-serif; }
    #loading { display:flex;align-items:center;justify-content:center;height:100px;color:#888;font-size:13px; }
    #error { padding:12px;color:#c0392b;font-size:12px;background:#fdf2f2;border-radius:8px;margin:8px;word-break:break-word;white-space:pre-wrap; }
  </style>
</head>
<body>
  <div id="loading">Rendering visualization…</div>
  <div id="root"></div>
  <script>
    var __src = ${jsonSrc};
    function showErr(msg) {
      var ld = document.getElementById('loading'); if (ld) ld.style.display = 'none';
      var el = document.getElementById('error') || document.createElement('div');
      el.id = 'error'; el.textContent = 'Render error: ' + msg;
      if (!el.parentNode) document.body.appendChild(el);
    }
    window.onerror = function(msg, s, l, c, err) { showErr(err ? err.message : msg); return true; };
    window.addEventListener('load', function() {
      try {
        // transform-modules-commonjs converts any import/export statements Claude
        // includes (despite being told not to) into require()/exports calls via a
        // real parser, so multi-line imports are handled correctly.
        var compiled = Babel.transform(__src, {
          // runtime: 'classic' compiles JSX to React.createElement(...) calls using the
          // global React — the default 'automatic' runtime instead emits its own
          // import of react/jsx-runtime, which our require() shim can't resolve.
          presets: [['react', { runtime: 'classic' }]],
          plugins: ['transform-modules-commonjs'],
        }).code;
        var __module = { exports: {} };
        function require(name) {
          if (name === 'react') return React;
          if (name === 'react-dom' || name === 'react-dom/client') return ReactDOM;
          throw new Error('Cannot resolve module "' + name + '"');
        }
        // new Function receives React hooks and a require/module shim as explicit args
        var run = new Function(
          'React', 'useState', 'useEffect', 'useRef', 'useMemo', 'useCallback', 'require', 'module', 'exports',
          compiled + '\\n; if (typeof App !== "undefined") return App;' +
          ' if (module.exports && module.exports.default) return module.exports.default;' +
          ' if (typeof module.exports === "function") return module.exports;' +
          ' throw new Error("Component named App not found in generated code.");'
        );
        var App = run(
          React, React.useState, React.useEffect, React.useRef, React.useMemo, React.useCallback,
          require, __module, __module.exports
        );
        document.getElementById('loading').style.display = 'none';
        ReactDOM.createRoot(document.getElementById('root')).render(React.createElement(App));
      } catch (e) { showErr(e.message || String(e)); }
    });
  </script>
</body>
</html>`;

  return (
    <div className="rounded-2xl border border-border bg-bg p-3">
      <div className="text-xs font-semibold text-muted">{title}</div>
      <div className="mt-2">
        <iframe
          srcDoc={html}
          className="w-full rounded-xl"
          style={{ height: 420, border: "none" }}
          title={title}
        />
      </div>
    </div>
  );
}

export function DiagramPanel({ viz }: { viz: Visualization }) {
  if (viz.kind === "react") {
    return <ReactVizFrame title={viz.title} reactCode={viz.reactCode} />;
  }

  return (
    <div className="rounded-2xl border border-border bg-bg p-3">
      <div className="text-xs font-semibold text-muted">{viz.title}</div>
      <div className="mt-2 overflow-auto">
        {viz.kind === "concept_map" ? (
          <ConceptMapSvg map={viz} />
        ) : (
          <BlockDiagramSvg diagram={viz} />
        )}
      </div>
    </div>
  );
}
