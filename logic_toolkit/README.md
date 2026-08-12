# Intelligent Logic Verification and Automated Reasoning Toolkit

CE 474 — Logic of Computer Science, UMaT — Group Project 2

A web application (Python/Flask backend, HTML/CSS/JavaScript frontend) that
solves propositional logic problems automatically: truth tables, logical
equivalence, CNF conversion, resolution theorem proving, SAT solving, a
simple predicate-logic translator, and a proof assistant.

## 1. Requirements

- Python 3.9 or newer
- pip

No external logic/SAT libraries are used — the parser, evaluator, CNF
converter, resolution prover, and DPLL SAT solver are all implemented from
scratch in `logic_engine.py`.

## 2. Installation

```bash
# 1. Unzip the project and enter the folder
cd logic_toolkit

# 2. (Recommended) create a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

## 3. Running the application

```bash
python app.py
```

Then open **http://127.0.0.1:5000** in a browser.

## 4. Project structure

```
logic_toolkit/
├── app.py              # Flask app / JSON API routes
├── logic_engine.py      # Parser, evaluator, CNF, resolution, DPLL SAT, predicate translator
├── requirements.txt
├── templates/
│   └── index.html       # Single-page UI (8 module tabs)
├── static/
│   ├── style.css
│   └── script.js
└── README.md
```

## 5. Formula syntax

| Meaning   | Accepted symbols   |
|-----------|---------------------|
| NOT       | `~`  `!`             |
| AND       | `^`  `&`              |
| OR        | `v`  `|`              |
| IMPLIES   | `->`                  |
| IFF       | `<->`                 |
| Grouping  | `( )`                 |

Variables are any identifier starting with a letter, e.g. `P`, `Q`, `R1`,
`Rain`. Example: `(P -> Q) ^ (Q -> R)`.

## 6. Quick tour of the modules

1. **Truth Table Generator** — enumerates all assignments for a formula.
2. **Equivalence Checker** — compares two formulas row-by-row.
3. **CNF Converter** — De Morgan + distribution to Conjunctive Normal Form.
4. **Resolution Theorem Prover** — premises + negated conclusion, searches
   for the empty clause; reports Valid / Invalid / Unsatisfiable.
5. **SAT Solver** — DPLL with unit propagation and pure-literal elimination.
6. **Predicate Logic Translator** — rule-based translation of simple English
   sentences ("Every X …", "Some X …", "No X …", "X is Y").
7. **Proof Assistant** — resolution refutation, direct truth-table proof, or
   proof by contrapositive.
8. **Architecture** — a diagram of the input → parser → engine → API → UI
   pipeline.

## 7. Testing

`logic_engine.py` was validated against the worked examples in the project
brief (truth table for `(P -> Q) ^ (Q -> R)`, equivalence of `P -> Q` and
`~P v Q`, CNF of `(P -> Q)`, and the predicate translation of
"Every student passed Logic."), plus classic syllogisms (e.g. `P -> Q`,
`Q -> R` therefore `P -> R`) and known SAT/UNSAT formulas.
