"""
app.py - Flask backend for the Intelligent Logic Verification and
Automated Reasoning Toolkit (CE 474 - Logic of Computer Science, UMaT).

Run with:  python app.py
Then open: http://127.0.0.1:5000
"""

from flask import Flask, request, jsonify, render_template

import logic_engine as le

app = Flask(__name__)


def bad_request(message):
    return jsonify({"error": message}), 400


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/truthtable", methods=["POST"])
def api_truthtable():
    data = request.get_json(force=True, silent=True) or {}
    formula = data.get("formula", "")
    try:
        return jsonify(le.truth_table(formula))
    except le.LogicError as e:
        return bad_request(str(e))


@app.route("/api/equivalence", methods=["POST"])
def api_equivalence():
    data = request.get_json(force=True, silent=True) or {}
    f1, f2 = data.get("formula1", ""), data.get("formula2", "")
    try:
        return jsonify(le.check_equivalence(f1, f2))
    except le.LogicError as e:
        return bad_request(str(e))


@app.route("/api/cnf", methods=["POST"])
def api_cnf():
    data = request.get_json(force=True, silent=True) or {}
    formula = data.get("formula", "")
    try:
        return jsonify(le.convert_to_cnf(formula))
    except le.LogicError as e:
        return bad_request(str(e))


@app.route("/api/resolution", methods=["POST"])
def api_resolution():
    data = request.get_json(force=True, silent=True) or {}
    premises = data.get("premises", [])
    conclusion = data.get("conclusion", "")
    if not conclusion.strip():
        return bad_request("A conclusion formula is required.")
    try:
        return jsonify(le.resolution_prove(premises, conclusion))
    except le.LogicError as e:
        return bad_request(str(e))


@app.route("/api/sat", methods=["POST"])
def api_sat():
    data = request.get_json(force=True, silent=True) or {}
    formula = data.get("formula", "")
    try:
        return jsonify(le.sat_solve(formula))
    except le.LogicError as e:
        return bad_request(str(e))


@app.route("/api/predicate", methods=["POST"])
def api_predicate():
    data = request.get_json(force=True, silent=True) or {}
    sentence = data.get("sentence", "")
    try:
        return jsonify(le.translate_to_predicate_logic(sentence))
    except le.LogicError as e:
        return bad_request(str(e))


@app.route("/api/proof", methods=["POST"])
def api_proof():
    data = request.get_json(force=True, silent=True) or {}
    premises = data.get("premises", [])
    conclusion = data.get("conclusion", "")
    method = data.get("method", "resolution")
    if not conclusion.strip():
        return bad_request("A conclusion formula is required.")
    try:
        return jsonify(le.run_proof(premises, conclusion, method))
    except le.LogicError as e:
        return bad_request(str(e))


if __name__ == "__main__":
    app.run(debug=True)
