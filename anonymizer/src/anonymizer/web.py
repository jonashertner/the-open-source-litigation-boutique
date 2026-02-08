"""
Litigation Anonymizer — Web Interface
======================================
Simple Flask app for browser-based anonymization.

Run:
    python -m anonymizer.web
    # or: anonymize-web (after pip install .[web])

Open http://localhost:5000
"""

import os
import json
import tempfile
from pathlib import Path

try:
    from flask import (
        Flask, render_template_string, request,
        send_file, jsonify, redirect, url_for,
    )
except ImportError:
    raise ImportError("Web interface requires Flask. Install: pip install flask")

from anonymizer.engine import AnonymizationEngine
from anonymizer.mapping import MappingTable
from anonymizer.extract import extract_text

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB

# Temp directory for uploads and mappings
WORK_DIR = Path(tempfile.mkdtemp(prefix="anonymizer_"))

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Litigation Anonymizer</title>
    <style>
        :root {
            --bg: #fafaf9; --fg: #1c1917; --accent: #292524;
            --border: #d6d3d1; --muted: #78716c;
            --red: #dc2626; --green: #16a34a; --yellow: #ca8a04;
            --surface: #ffffff;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif;
            background: var(--bg); color: var(--fg);
            line-height: 1.6; padding: 2rem;
            max-width: 900px; margin: 0 auto;
        }
        h1 { font-size: 1.5rem; font-weight: 600; margin-bottom: 0.25rem; }
        .subtitle { color: var(--muted); font-size: 0.875rem; margin-bottom: 2rem; }
        .card {
            background: var(--surface); border: 1px solid var(--border);
            border-radius: 8px; padding: 1.5rem; margin-bottom: 1.5rem;
        }
        label { display: block; font-weight: 500; margin-bottom: 0.375rem; font-size: 0.875rem; }
        input[type="text"], textarea, select {
            width: 100%; padding: 0.5rem 0.75rem; border: 1px solid var(--border);
            border-radius: 6px; font-size: 0.875rem; font-family: inherit;
        }
        textarea { min-height: 200px; font-family: 'SF Mono', 'Fira Code', monospace; font-size: 0.8125rem; }
        .file-upload {
            border: 2px dashed var(--border); border-radius: 8px; padding: 2rem;
            text-align: center; cursor: pointer; transition: border-color 0.2s;
        }
        .file-upload:hover { border-color: var(--accent); }
        .file-upload input { display: none; }
        .file-upload p { color: var(--muted); font-size: 0.875rem; }
        .file-upload .formats { font-size: 0.75rem; color: var(--muted); margin-top: 0.5rem; }
        button {
            background: var(--accent); color: white; border: none;
            padding: 0.625rem 1.25rem; border-radius: 6px; font-size: 0.875rem;
            font-weight: 500; cursor: pointer; transition: opacity 0.2s;
        }
        button:hover { opacity: 0.85; }
        button:disabled { opacity: 0.4; cursor: not-allowed; }
        .row { display: flex; gap: 1rem; align-items: end; }
        .row > * { flex: 1; }
        .definitions { margin-top: 0.5rem; }
        .def-row { display: flex; gap: 0.5rem; margin-bottom: 0.375rem; align-items: center; }
        .def-row input { flex: 1; }
        .def-row .arrow { color: var(--muted); flex: 0 0 auto; font-size: 0.875rem; }
        .add-def {
            background: transparent; color: var(--accent); padding: 0.25rem 0;
            font-size: 0.8125rem; text-decoration: underline;
        }
        .add-def:hover { opacity: 0.7; }
        .result { margin-top: 1rem; }
        .stats { display: flex; gap: 1.5rem; margin-bottom: 1rem; flex-wrap: wrap; }
        .stat { font-size: 0.8125rem; }
        .stat strong { font-size: 1.125rem; display: block; }
        .badge {
            display: inline-block; padding: 0.125rem 0.5rem; border-radius: 999px;
            font-size: 0.75rem; font-weight: 500;
        }
        .badge-green { background: #dcfce7; color: var(--green); }
        .badge-yellow { background: #fef9c3; color: var(--yellow); }
        .badge-red { background: #fee2e2; color: var(--red); }
        .warning { color: var(--yellow); font-size: 0.8125rem; margin-top: 0.5rem; }
        .actions { display: flex; gap: 0.75rem; margin-top: 1rem; }
        .btn-secondary {
            background: transparent; color: var(--accent); border: 1px solid var(--border);
        }
        footer { text-align: center; color: var(--muted); font-size: 0.75rem; margin-top: 3rem; }
        .security-note {
            background: #fef9c3; border: 1px solid #fde68a; border-radius: 6px;
            padding: 0.75rem 1rem; font-size: 0.8125rem; margin-bottom: 1.5rem;
        }
    </style>
</head>
<body>
    <h1>Litigation Anonymizer</h1>
    <p class="subtitle">Swiss-law-compliant document anonymization</p>

    <div class="security-note">
        ⚠ All processing is local. Files are not sent to any external service.
        Uploaded files are deleted after processing.
    </div>

    <form method="POST" enctype="multipart/form-data" action="/anonymize">
        <div class="card">
            <div class="row" style="margin-bottom: 1rem;">
                <div>
                    <label for="matter">Matter ID</label>
                    <input type="text" id="matter" name="matter" placeholder="M-2026-001" value="{{ matter or '' }}">
                </div>
                <div>
                    <label for="mode">Mode</label>
                    <select id="mode" name="mode">
                        <option value="anonymize">Anonymize</option>
                        <option value="restore">Restore (de-anonymize)</option>
                    </select>
                </div>
            </div>

            <label>Upload file or paste text</label>
            <div class="file-upload" onclick="document.getElementById('file').click()">
                <input type="file" id="file" name="file" accept=".pdf,.docx,.doc,.txt,.md,.rtf">
                <p id="file-label">Click to upload or drag & drop</p>
                <p class="formats">PDF, DOCX, DOC, TXT, MD, RTF</p>
            </div>

            <div style="text-align: center; color: var(--muted); margin: 0.75rem 0; font-size: 0.8125rem;">or</div>

            <label for="text">Paste text</label>
            <textarea id="text" name="text" placeholder="Paste document text here...">{{ text or '' }}</textarea>

            <label style="margin-top: 1rem;">Pre-defined mappings (optional)</label>
            <div class="definitions" id="definitions">
                <div class="def-row">
                    <input type="text" name="def_original[]" placeholder="Real name (e.g. Hans Müller)">
                    <span class="arrow">→</span>
                    <input type="text" name="def_placeholder[]" placeholder="Placeholder (e.g. Kläger)">
                </div>
            </div>
            <button type="button" class="add-def" onclick="addDefinition()">+ Add mapping</button>
        </div>

        <button type="submit">Anonymize</button>

        {% if mapping_path %}
            <input type="hidden" name="mapping_path" value="{{ mapping_path }}">
        {% endif %}
    </form>

    {% if result %}
    <div class="card result">
        <h2 style="font-size: 1.125rem; margin-bottom: 0.75rem;">Result</h2>

        <div class="stats">
            <div class="stat">
                <strong>{{ result.replacements }}</strong>
                replacements
            </div>
            <div class="stat">
                <strong>{{ result.preserved }}</strong>
                preserved refs
            </div>
            <div class="stat">
                <strong>{{ result.detections|length }}</strong>
                detections
            </div>
            <div class="stat">
                {% if leaks %}
                    <span class="badge badge-red">{{ leaks|length }} leaks</span>
                {% else %}
                    <span class="badge badge-green">Clean</span>
                {% endif %}
            </div>
        </div>

        {% if result.warnings %}
            {% for w in result.warnings %}
                <p class="warning">⚠ {{ w }}</p>
            {% endfor %}
        {% endif %}

        <label for="output">Anonymized text</label>
        <textarea id="output" readonly style="min-height: 300px;">{{ result.text }}</textarea>

        <div class="actions">
            <button type="button" onclick="copyOutput()">Copy to clipboard</button>
            <a href="/download/text"><button type="button" class="btn-secondary">Download .txt</button></a>
            <a href="/download/mapping"><button type="button" class="btn-secondary">Download mapping</button></a>
        </div>

        {% if leaks %}
        <div style="margin-top: 1rem;">
            <p style="font-weight: 500; color: var(--red); font-size: 0.875rem;">Verification warnings:</p>
            {% for leak in leaks %}
                <p style="font-size: 0.8125rem; color: var(--red);">{{ leak }}</p>
            {% endfor %}
        </div>
        {% endif %}
    </div>

    {% if mapping_entries %}
    <div class="card">
        <h2 style="font-size: 1.125rem; margin-bottom: 0.75rem;">Mapping Table</h2>
        <table style="width: 100%; font-size: 0.8125rem; border-collapse: collapse;">
            <thead>
                <tr style="border-bottom: 1px solid var(--border); text-align: left;">
                    <th style="padding: 0.375rem 0;">Placeholder</th>
                    <th style="padding: 0.375rem 0;">Original</th>
                    <th style="padding: 0.375rem 0;">Type</th>
                    <th style="padding: 0.375rem 0;">Count</th>
                </tr>
            </thead>
            <tbody>
                {% for e in mapping_entries %}
                <tr style="border-bottom: 1px solid #f5f5f4;">
                    <td style="padding: 0.375rem 0; font-family: monospace;">{{ e.placeholder }}</td>
                    <td style="padding: 0.375rem 0;">{{ e.original }}</td>
                    <td style="padding: 0.375rem 0;">{{ e.entity_type }}</td>
                    <td style="padding: 0.375rem 0;">{{ e.occurrences }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
    {% endif %}
    {% endif %}

    <footer>
        <p>The Open Source Litigation Boutique — Anonymizer v0.2.0</p>
        <p>All processing is local. No data leaves your machine.</p>
    </footer>

    <script>
        document.getElementById('file').addEventListener('change', function() {
            var label = document.getElementById('file-label');
            label.textContent = this.files[0] ? this.files[0].name : 'Click to upload or drag & drop';
        });
        function addDefinition() {
            var div = document.getElementById('definitions');
            var row = document.createElement('div');
            row.className = 'def-row';
            row.innerHTML = '<input type="text" name="def_original[]" placeholder="Real name">'
                + '<span class="arrow">→</span>'
                + '<input type="text" name="def_placeholder[]" placeholder="Placeholder">';
            div.appendChild(row);
        }
        function copyOutput() {
            var el = document.getElementById('output');
            el.select();
            document.execCommand('copy');
            event.target.textContent = 'Copied!';
            setTimeout(function() { event.target.textContent = 'Copy to clipboard'; }, 2000);
        }
    </script>
</body>
</html>
"""

# Store latest results for download
_latest = {"text": None, "mapping_path": None}


@app.route("/", methods=["GET"])
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route("/anonymize", methods=["POST"])
def anonymize():
    matter = request.form.get("matter", "UNASSIGNED")
    mode = request.form.get("mode", "anonymize")
    text_input = request.form.get("text", "")

    # Load or create mapping
    mapping_path_str = request.form.get("mapping_path", "")
    if mapping_path_str and Path(mapping_path_str).exists():
        mt = MappingTable.load(mapping_path_str)
    else:
        mt = MappingTable(matter_id=matter)

    # Manual definitions
    originals = request.form.getlist("def_original[]")
    placeholders = request.form.getlist("def_placeholder[]")
    for orig, plac in zip(originals, placeholders):
        if orig.strip() and plac.strip():
            from anonymizer.cli import _infer_type
            mt.add_manual(orig.strip(), plac.strip(), _infer_type(plac))

    # Get text from file or textarea
    file = request.files.get("file")
    if file and file.filename:
        # Save temp, extract text
        tmp = WORK_DIR / file.filename
        file.save(str(tmp))
        try:
            text = extract_text(str(tmp))
        except Exception as e:
            return render_template_string(
                HTML_TEMPLATE, error=str(e), matter=matter,
            )
        finally:
            tmp.unlink(missing_ok=True)
    elif text_input.strip():
        text = text_input
    else:
        return render_template_string(HTML_TEMPLATE, matter=matter)

    engine = AnonymizationEngine(use_ner=True)

    if mode == "restore":
        entries = sorted(mt.entries.values(), key=lambda e: len(e.placeholder), reverse=True)
        restored = text
        for entry in entries:
            restored = restored.replace(entry.placeholder, entry.original)

        class FakeResult:
            def __init__(self):
                self.text = restored
                self.replacements = sum(1 for e in entries if e.placeholder in text)
                self.preserved = 0
                self.detections = []
                self.warnings = []

        result = FakeResult()
        leaks = []
    else:
        result = engine.anonymize(text, mt)
        leaks = engine.verify(result.text, mt)

    # Save for download
    mapping_out = WORK_DIR / f"mapping-{matter}.json"
    mt.save(str(mapping_out))
    _latest["text"] = result.text
    _latest["mapping_path"] = str(mapping_out)

    mapping_entries = sorted(mt.entries.values(), key=lambda e: e.placeholder)

    return render_template_string(
        HTML_TEMPLATE,
        result=result,
        leaks=leaks,
        matter=matter,
        mapping_path=str(mapping_out),
        mapping_entries=mapping_entries,
    )


@app.route("/download/text")
def download_text():
    if _latest["text"] is None:
        return redirect(url_for("index"))
    tmp = WORK_DIR / "anonymized.txt"
    tmp.write_text(_latest["text"], encoding="utf-8")
    return send_file(str(tmp), as_attachment=True, download_name="anonymized.txt")


@app.route("/download/mapping")
def download_mapping():
    if _latest["mapping_path"] is None:
        return redirect(url_for("index"))
    return send_file(
        _latest["mapping_path"], as_attachment=True,
        download_name="mapping.json",
    )


def main():
    port = int(os.environ.get("PORT", 5000))
    host = os.environ.get("HOST", "127.0.0.1")
    print(f"\n  Litigation Anonymizer")
    print(f"  http://{host}:{port}\n")
    print(f"  All processing is local. No data leaves your machine.\n")
    app.run(host=host, port=port, debug=False)


if __name__ == "__main__":
    main()
