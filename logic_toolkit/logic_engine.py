"""
logic_engine.py
Core reasoning engine for the Intelligent Logic Verification and
Automated Reasoning Toolkit (CE 474 - Logic of Computer Science, UMaT).

Implements, from scratch (no external logic libraries):
  - Tokenizer / recursive-descent parser for propositional logic
  - Formula evaluation & variable extraction
  - Truth table generation
  - Logical equivalence checking
  - CNF conversion (De Morgan + distribution)
  - Resolution refutation theorem proving
  - DPLL SAT solving
  - A light rule-based predicate-logic translator
  - A proof assistant (resolution / truth-table / contrapositive)

AST representation (simple nested tuples):
    ('VAR', name)
    ('NOT', node)
    ('AND', left, right)
    ('OR', left, right)
    ('IMPLIES', left, right)
    ('IFF', left, right)
"""

import re
import itertools


class LogicError(Exception):
    """Raised for malformed / invalid logical expressions."""
    pass


# --------------------------------------------------------------------------
# Tokenizer
# --------------------------------------------------------------------------

TOKEN_SPEC = [
    ("IFF", r"<->|<=>"),
    ("IMPLIES", r"->|=>"),
    ("LPAREN", r"\("),
    ("RPAREN", r"\)"),
    ("NOT", r"~|!|\u00ac"),
    ("AND", r"\^|&|\u2227"),
    ("OR", r"\||\u2228"),
    ("IDENT", r"[A-Za-z_][A-Za-z0-9_]*"),
    ("SKIP", r"\s+"),
    ("MISMATCH", r"."),
]
MASTER_RE = re.compile("|".join(f"(?P<{n}>{p})" for n, p in TOKEN_SPEC))


def tokenize(text):
    tokens = []
    for m in MASTER_RE.finditer(text):
        kind = m.lastgroup
        value = m.group()
        if kind == "SKIP":
            continue
        if kind == "MISMATCH":
            raise LogicError(f"Unexpected character '{value}' in formula.")
        if kind == "IDENT" and value == "v":
            # bare lowercase 'v' is the OR connective (as used in the spec)
            kind = "OR"
        tokens.append((kind, value))
    tokens.append(("EOF", ""))
    return tokens


# --------------------------------------------------------------------------
# Recursive-descent parser
#   iff -> implies ('<->' implies)*
#   implies -> or ('->' implies)?      (right-associative)
#   or -> and ('OR' and)*
#   and -> not ('AND' not)*
#   not -> 'NOT' not | atom
#   atom -> IDENT | '(' iff ')'
# --------------------------------------------------------------------------

class Parser:
    def __init__(self, tokens, original):
        self.tokens = tokens
        self.pos = 0
        self.original = original

    def peek(self):
        return self.tokens[self.pos]

    def advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def expect(self, kind):
        tok = self.peek()
        if tok[0] != kind:
            raise LogicError(
                f"Expected '{kind}' but found '{tok[1] or 'end of input'}' "
                f"while parsing: {self.original}"
            )
        return self.advance()

    def parse(self):
        node = self.parse_iff()
        if self.peek()[0] != "EOF":
            raise LogicError(f"Unexpected token '{self.peek()[1]}' in formula.")
        return node

    def parse_iff(self):
        node = self.parse_implies()
        while self.peek()[0] == "IFF":
            self.advance()
            right = self.parse_implies()
            node = ("IFF", node, right)
        return node

    def parse_implies(self):
        node = self.parse_or()
        if self.peek()[0] == "IMPLIES":
            self.advance()
            right = self.parse_implies()  # right-associative
            node = ("IMPLIES", node, right)
        return node

    def parse_or(self):
        node = self.parse_and()
        while self.peek()[0] == "OR":
            self.advance()
            right = self.parse_and()
            node = ("OR", node, right)
        return node

    def parse_and(self):
        node = self.parse_not()
        while self.peek()[0] == "AND":
            self.advance()
            right = self.parse_not()
            node = ("AND", node, right)
        return node

    def parse_not(self):
        if self.peek()[0] == "NOT":
            self.advance()
            return ("NOT", self.parse_not())
        return self.parse_atom()

    def parse_atom(self):
        tok = self.peek()
        if tok[0] == "IDENT":
            self.advance()
            return ("VAR", tok[1])
        if tok[0] == "LPAREN":
            self.advance()
            node = self.parse_iff()
            self.expect("RPAREN")
            return node
        raise LogicError(
            f"Unexpected token '{tok[1] or 'end of input'}' in formula: {self.original}"
        )


def parse_formula(text):
    text = text.strip()
    if not text:
        raise LogicError("Empty formula.")
    tokens = tokenize(text)
    parser = Parser(tokens, text)
    return parser.parse()


# --------------------------------------------------------------------------
# Evaluation & variable extraction
# --------------------------------------------------------------------------

def get_variables(node, acc=None):
    if acc is None:
        acc = set()
    tag = node[0]
    if tag == "VAR":
        acc.add(node[1])
    elif tag == "NOT":
        get_variables(node[1], acc)
    else:
        get_variables(node[1], acc)
        get_variables(node[2], acc)
    return acc


def evaluate(node, assignment):
    tag = node[0]
    if tag == "VAR":
        if node[1] not in assignment:
            raise LogicError(f"No truth value assigned to '{node[1]}'.")
        return assignment[node[1]]
    if tag == "NOT":
        return not evaluate(node[1], assignment)
    if tag == "AND":
        return evaluate(node[1], assignment) and evaluate(node[2], assignment)
    if tag == "OR":
        return evaluate(node[1], assignment) or evaluate(node[2], assignment)
    if tag == "IMPLIES":
        return (not evaluate(node[1], assignment)) or evaluate(node[2], assignment)
    if tag == "IFF":
        return evaluate(node[1], assignment) == evaluate(node[2], assignment)
    raise LogicError(f"Unknown node type '{tag}'.")


def pretty(node):
    tag = node[0]
    if tag == "VAR":
        return node[1]
    if tag == "NOT":
        inner = pretty(node[1])
        if node[1][0] not in ("VAR",):
            inner = f"({inner})"
        return f"~{inner}"
    sym = {"AND": "^", "OR": "v", "IMPLIES": "->", "IFF": "<->"}[tag]
    left = pretty(node[1])
    right = pretty(node[2])
    return f"({left} {sym} {right})"


# --------------------------------------------------------------------------
# Truth table
# --------------------------------------------------------------------------

def truth_table(formula_text):
    ast = parse_formula(formula_text)
    variables = sorted(get_variables(ast))
    if not variables:
        raise LogicError("Formula contains no propositional variables.")
    rows = []
    for combo in itertools.product([True, False], repeat=len(variables)):
        assignment = dict(zip(variables, combo))
        value = evaluate(ast, assignment)
        rows.append({"assignment": assignment, "value": value})
    return {
        "formula": formula_text,
        "normalized": pretty(ast),
        "variables": variables,
        "rows": rows,
        "tautology": all(r["value"] for r in rows),
        "contradiction": all(not r["value"] for r in rows),
        "satisfiable": any(r["value"] for r in rows),
    }


# --------------------------------------------------------------------------
# Equivalence checking
# --------------------------------------------------------------------------

def check_equivalence(formula1, formula2):
    ast1 = parse_formula(formula1)
    ast2 = parse_formula(formula2)
    variables = sorted(get_variables(ast1) | get_variables(ast2))
    rows = []
    equivalent = True
    counterexample = None
    for combo in itertools.product([True, False], repeat=len(variables)) if variables else [()]:
        assignment = dict(zip(variables, combo))
        v1 = evaluate(ast1, assignment)
        v2 = evaluate(ast2, assignment)
        rows.append({"assignment": assignment, "value1": v1, "value2": v2, "match": v1 == v2})
        if v1 != v2:
            equivalent = False
            if counterexample is None:
                counterexample = assignment
    return {
        "formula1": formula1,
        "formula2": formula2,
        "normalized1": pretty(ast1),
        "normalized2": pretty(ast2),
        "variables": variables,
        "rows": rows,
        "equivalent": equivalent,
        "counterexample": counterexample,
    }


# --------------------------------------------------------------------------
# CNF conversion
# --------------------------------------------------------------------------

def eliminate_iff(node):
    tag = node[0]
    if tag == "VAR":
        return node
    if tag == "NOT":
        return ("NOT", eliminate_iff(node[1]))
    left = eliminate_iff(node[1])
    right = eliminate_iff(node[2])
    if tag == "IFF":
        return ("AND", ("IMPLIES", left, right), ("IMPLIES", right, left))
    return (tag, left, right)


def eliminate_implies(node):
    tag = node[0]
    if tag == "VAR":
        return node
    if tag == "NOT":
        return ("NOT", eliminate_implies(node[1]))
    left = eliminate_implies(node[1])
    right = eliminate_implies(node[2])
    if tag == "IMPLIES":
        return ("OR", ("NOT", left), right)
    return (tag, left, right)


def push_negation(node):
    tag = node[0]
    if tag == "VAR":
        return node
    if tag == "NOT":
        inner = node[1]
        if inner[0] == "NOT":
            return push_negation(inner[1])
        if inner[0] == "AND":
            return ("OR", push_negation(("NOT", inner[1])), push_negation(("NOT", inner[2])))
        if inner[0] == "OR":
            return ("AND", push_negation(("NOT", inner[1])), push_negation(("NOT", inner[2])))
        if inner[0] == "VAR":
            return ("NOT", inner)
        raise LogicError("Formula must be free of -> and <-> before pushing negation.")
    left = push_negation(node[1])
    right = push_negation(node[2])
    return (tag, left, right)


def distribute(node):
    tag = node[0]
    if tag in ("VAR",):
        return node
    if tag == "NOT":
        return node  # already a literal at this stage
    if tag == "AND":
        return ("AND", distribute(node[1]), distribute(node[2]))
    if tag == "OR":
        left = distribute(node[1])
        right = distribute(node[2])
        if left[0] == "AND":
            return ("AND", distribute(("OR", left[1], right)), distribute(("OR", left[2], right)))
        if right[0] == "AND":
            return ("AND", distribute(("OR", left, right[1])), distribute(("OR", left, right[2])))
        return ("OR", left, right)
    raise LogicError(f"Unexpected node '{tag}' during CNF distribution.")


def to_cnf_ast(node):
    node = eliminate_iff(node)
    node = eliminate_implies(node)
    node = push_negation(node)
    # distribute repeatedly until no change (handles deep nesting robustly)
    prev = None
    cur = node
    for _ in range(200):
        prev = cur
        cur = distribute(cur)
        if cur == prev:
            break
    return cur


def _flatten(node, tag, acc):
    if node[0] == tag:
        _flatten(node[1], tag, acc)
        _flatten(node[2], tag, acc)
    else:
        acc.append(node)
    return acc


def cnf_to_clauses(cnf_ast):
    """Return list[frozenset[(name, positive:bool)]] from a CNF AST."""
    conjuncts = _flatten(cnf_ast, "AND", [])
    clauses = []
    for conj in conjuncts:
        literals = _flatten(conj, "OR", [])
        clause = set()
        for lit in literals:
            if lit[0] == "VAR":
                clause.add((lit[1], True))
            elif lit[0] == "NOT" and lit[1][0] == "VAR":
                clause.add((lit[1][1], False))
            else:
                raise LogicError("Formula did not reduce to clausal form.")
        clauses.append(frozenset(clause))
    return clauses


def clause_to_string(clause):
    if not clause:
        return "\u25A1"  # empty clause / box symbol
    parts = []
    for name, positive in sorted(clause):
        parts.append(name if positive else f"~{name}")
    return "(" + " v ".join(parts) + ")"


def clauses_to_string(clauses):
    if not clauses:
        return "TRUE"
    return " ^ ".join(clause_to_string(c) for c in clauses)


def convert_to_cnf(formula_text):
    ast = parse_formula(formula_text)
    cnf_ast = to_cnf_ast(ast)
    clauses = cnf_to_clauses(cnf_ast)
    return {
        "formula": formula_text,
        "normalized": pretty(ast),
        "cnf": pretty(cnf_ast),
        "clauses": [clause_to_string(c) for c in clauses],
        "clauses_conjunction": clauses_to_string(clauses),
    }


# --------------------------------------------------------------------------
# Resolution refutation
# --------------------------------------------------------------------------

def formula_to_clauses(formula_text):
    ast = parse_formula(formula_text)
    cnf_ast = to_cnf_ast(ast)
    return cnf_to_clauses(cnf_ast)


def negate_formula_text(formula_text):
    ast = parse_formula(formula_text)
    neg = ("NOT", ast)
    return pretty(neg)


def resolve_pair(c1, c2):
    """Return list of resolvents (frozensets) obtainable from c1, c2."""
    resolvents = []
    for lit in c1:
        comp = (lit[0], not lit[1])
        if comp in c2:
            new_clause = (c1 - {lit}) | (c2 - {comp})
            # skip tautologies (clause containing both P and ~P)
            names_pos = {n for n, p in new_clause if p}
            names_neg = {n for n, p in new_clause if not p}
            if names_pos & names_neg:
                continue
            resolvents.append(frozenset(new_clause))
    return resolvents


def run_resolution(clauses, max_steps=4000):
    """
    clauses: list[frozenset]
    Returns (derived_empty: bool, trace: list[str], final_clauses: set)
    """
    clause_set = set(clauses)
    trace = []
    step = 0
    origin = {c: "premise" for c in clause_set}
    changed = True
    while changed:
        changed = False
        clause_list = list(clause_set)
        n = len(clause_list)
        for i in range(n):
            for j in range(i + 1, n):
                step += 1
                if step > max_steps:
                    return False, trace, clause_set
                c1, c2 = clause_list[i], clause_list[j]
                for resolvent in resolve_pair(c1, c2):
                    if resolvent not in clause_set:
                        trace.append(
                            f"Resolve {clause_to_string(c1)}  and  {clause_to_string(c2)}"
                            f"  =>  {clause_to_string(resolvent)}"
                        )
                        if len(resolvent) == 0:
                            return True, trace, clause_set
                        clause_set.add(resolvent)
                        changed = True
    return False, trace, clause_set


def resolution_prove(premises, conclusion):
    """
    premises: list[str], conclusion: str
    Determines whether premises |- conclusion using resolution refutation.
    """
    premise_clauses = []
    for p in premises:
        if not p.strip():
            continue
        premise_clauses.extend(formula_to_clauses(p))

    # 1. Check premises alone for unsatisfiability
    unsat_premises, unsat_trace, _ = run_resolution(list(premise_clauses))
    if unsat_premises:
        return {
            "result": "Unsatisfiable",
            "explanation": (
                "The set of premises is contradictory (unsatisfiable) on its own — "
                "the empty clause was derived from the premises alone, before the "
                "conclusion was even considered."
            ),
            "premise_clauses": [clause_to_string(c) for c in premise_clauses],
            "negated_conclusion": None,
            "trace": unsat_trace,
        }

    # 2. Add negated conclusion, look for empty clause
    neg_conclusion_text = negate_formula_text(conclusion)
    neg_clauses = formula_to_clauses(neg_conclusion_text)
    all_clauses = list(premise_clauses) + list(neg_clauses)
    derived_empty, trace, final_clauses = run_resolution(all_clauses)

    return {
        "result": "Valid" if derived_empty else "Invalid",
        "explanation": (
            "The empty clause (\u25A1) was derived, so the premises logically entail the "
            "conclusion: the argument is VALID."
            if derived_empty else
            "Resolution saturated (no new clauses can be produced) without deriving the "
            "empty clause, so the premises do NOT entail the conclusion: the argument is "
            "INVALID."
        ),
        "premise_clauses": [clause_to_string(c) for c in premise_clauses],
        "negated_conclusion": neg_conclusion_text,
        "negated_conclusion_clauses": [clause_to_string(c) for c in neg_clauses],
        "trace": trace,
    }


# --------------------------------------------------------------------------
# DPLL SAT solver
# --------------------------------------------------------------------------

def simplify_clauses(clauses, assignment):
    """Apply a partial assignment; return (new_clauses, conflict:bool)."""
    new_clauses = []
    for clause in clauses:
        satisfied = False
        new_literals = set()
        for name, positive in clause:
            if name in assignment:
                if assignment[name] == positive:
                    satisfied = True
                    break
                # literal is false under assignment -> drop it
            else:
                new_literals.add((name, positive))
        if satisfied:
            continue
        if not new_literals:
            return None, True  # empty clause -> conflict
        new_clauses.append(frozenset(new_literals))
    return new_clauses, False


def dpll(clauses, assignment):
    clauses, conflict = simplify_clauses(clauses, assignment)
    if conflict:
        return None
    if not clauses:
        return assignment

    # unit propagation
    for clause in clauses:
        if len(clause) == 1:
            (name, positive), = tuple(clause)
            new_assignment = dict(assignment)
            new_assignment[name] = positive
            return dpll(clauses, new_assignment)

    # pure literal elimination
    polarity = {}
    pure_conflict = set()
    for clause in clauses:
        for name, positive in clause:
            if name in pure_conflict:
                continue
            if name not in polarity:
                polarity[name] = positive
            elif polarity[name] != positive:
                pure_conflict.add(name)
    for name, positive in polarity.items():
        if name not in pure_conflict:
            new_assignment = dict(assignment)
            new_assignment[name] = positive
            return dpll(clauses, new_assignment)

    # branch on the first remaining variable
    var = next(iter(clauses[0]))[0]
    for value in (True, False):
        new_assignment = dict(assignment)
        new_assignment[var] = value
        result = dpll(clauses, new_assignment)
        if result is not None:
            return result
    return None


def sat_solve(formula_text):
    ast = parse_formula(formula_text)
    all_vars = sorted(get_variables(ast))
    clauses = formula_to_clauses(formula_text)
    result = dpll(list(clauses), {})
    if result is None:
        return {
            "formula": formula_text,
            "normalized": pretty(ast),
            "satisfiable": False,
            "assignment": None,
            "variables": all_vars,
        }
    # fill in any variables DPLL didn't need to assign (don't-care)
    for v in all_vars:
        if v not in result:
            result[v] = True
    return {
        "formula": formula_text,
        "normalized": pretty(ast),
        "satisfiable": True,
        "assignment": {v: result[v] for v in all_vars},
        "variables": all_vars,
    }


# --------------------------------------------------------------------------
# Predicate logic translator (rule-based, "simple English statements")
# --------------------------------------------------------------------------

def _cap(word):
    return word[:1].upper() + word[1:]


def _verb_phrase_to_predicate(verb_phrase):
    """Turn a verb phrase like 'passed Logic' into ('Passed', 'Logic')."""
    words = verb_phrase.strip().split()
    if not words:
        raise LogicError("Could not find a verb in the statement.")
    verb = words[0]
    rest = " ".join(words[1:]).strip()
    return _cap(verb), rest


PREDICATE_PATTERNS = [
    # Every / All  <Subject> <verb phrase>.
    (re.compile(r"^(?:every|all)\s+([A-Za-z]+)s?\s+(.+?)\.?$", re.IGNORECASE), "forall_pos"),
    # No <Subject> <verb phrase>.
    (re.compile(r"^no\s+([A-Za-z]+)s?\s+(.+?)\.?$", re.IGNORECASE), "forall_neg"),
    # Some / A / An <Subject> <verb phrase>.
    (re.compile(r"^(?:some|a|an)\s+([A-Za-z]+)s?\s+(.+?)\.?$", re.IGNORECASE), "exists_pos"),
    # <ProperNoun> is/are <Adjective/Noun>.
    (re.compile(r"^([A-Za-z]+)\s+(?:is|are)\s+(?:not\s+)?([A-Za-z\s]+?)\.?$", re.IGNORECASE), "attribute"),
]


def translate_to_predicate_logic(sentence):
    text = sentence.strip()
    if not text:
        raise LogicError("Empty sentence.")
    stripped = text.rstrip(".")

    for pattern, kind in PREDICATE_PATTERNS:
        m = pattern.match(stripped)
        if not m:
            continue
        if kind == "forall_pos":
            subject, verb_phrase = m.groups()
            verb, obj = _verb_phrase_to_predicate(verb_phrase)
            subj_pred = _cap(subject)
            if obj:
                body = f"{verb}(x, {obj})"
            else:
                body = f"{verb}(x)"
            return {
                "sentence": sentence,
                "translation": f"forall x ({subj_pred}(x) -> {body})",
                "explanation": f"'Every {subject} ...' becomes a universally quantified implication.",
            }
        if kind == "forall_neg":
            subject, verb_phrase = m.groups()
            verb, obj = _verb_phrase_to_predicate(verb_phrase)
            subj_pred = _cap(subject)
            body = f"{verb}(x, {obj})" if obj else f"{verb}(x)"
            return {
                "sentence": sentence,
                "translation": f"forall x ({subj_pred}(x) -> ~{body})",
                "explanation": f"'No {subject} ...' becomes a universal implying the negated predicate.",
            }
        if kind == "exists_pos":
            subject, verb_phrase = m.groups()
            verb, obj = _verb_phrase_to_predicate(verb_phrase)
            subj_pred = _cap(subject)
            body = f"{verb}(x, {obj})" if obj else f"{verb}(x)"
            return {
                "sentence": sentence,
                "translation": f"exists x ({subj_pred}(x) ^ {body})",
                "explanation": f"'Some {subject} ...' becomes an existentially quantified conjunction.",
            }
        if kind == "attribute":
            subject, predicate = m.groups()
            pred_name = _cap(predicate.strip().split()[-1])
            negated = " not " in f" {stripped.lower()} "
            atom = f"{pred_name}({_cap(subject)})"
            translation = f"~{atom}" if negated else atom
            return {
                "sentence": sentence,
                "translation": translation,
                "explanation": "A ground statement about a named individual becomes a predicate applied to that constant.",
            }

    raise LogicError(
        "Could not translate this sentence. Try patterns such as "
        "'Every X verbed Y.', 'Some X verb Y.', 'No X verb Y.', or 'X is Y.'"
    )


# --------------------------------------------------------------------------
# Proof assistant
# --------------------------------------------------------------------------

def proof_by_resolution(premises, conclusion):
    result = resolution_prove(premises, conclusion)
    steps = []
    steps.append("Assume the negation of the conclusion and add it to the premises (proof by contradiction).")
    steps.append(f"Negated conclusion: {result.get('negated_conclusion')}")
    steps.append("Convert every premise and the negated conclusion into CNF clauses.")
    steps.extend(result["trace"] if result["trace"] else ["(no resolvable pairs were found)"])
    if result["result"] == "Valid":
        steps.append("The empty clause (contradiction) was derived, so the assumption is false "
                      "and the original conclusion must be TRUE given the premises. QED.")
    elif result["result"] == "Unsatisfiable":
        steps.append("The premises themselves are contradictory, so the argument is vacuously valid "
                      "but the premise set should be reviewed.")
    else:
        steps.append("No contradiction was found: the premises do not force the conclusion to be true.")
    return {"method": "Proof by Contradiction (Resolution Refutation)", "result": result["result"], "steps": steps}


def proof_by_truth_table(premises, conclusion):
    asts = [parse_formula(p) for p in premises if p.strip()]
    concl_ast = parse_formula(conclusion)
    variables = set()
    for a in asts:
        variables |= get_variables(a)
    variables |= get_variables(concl_ast)
    variables = sorted(variables)

    entails = True
    counterexample = None
    checked_rows = 0
    for combo in itertools.product([True, False], repeat=len(variables)) if variables else [()]:
        assignment = dict(zip(variables, combo))
        checked_rows += 1
        if all(evaluate(a, assignment) for a in asts):
            if not evaluate(concl_ast, assignment):
                entails = False
                counterexample = assignment
                break
    steps = [
        f"Enumerate all {2 ** len(variables) if variables else 1} truth assignments over {{{', '.join(variables) or 'no variables'}}}.",
        "For every row where ALL premises are true, check whether the conclusion is also true.",
    ]
    if entails:
        steps.append("No counterexample row was found: every row satisfying the premises also satisfies "
                      "the conclusion. The argument is semantically VALID.")
    else:
        steps.append(f"Counterexample found: {counterexample} makes all premises true but the conclusion false. "
                      "The argument is INVALID.")
    return {
        "method": "Direct Semantic Proof (Truth Table)",
        "result": "Valid" if entails else "Invalid",
        "steps": steps,
    }


def proof_by_contrapositive(conclusion):
    ast = parse_formula(conclusion)
    if ast[0] != "IMPLIES":
        raise LogicError("Proof by contrapositive requires the conclusion to be a single "
                          "implication of the form 'A -> B'.")
    a, b = ast[1], ast[2]
    contrapositive = ("IMPLIES", ("NOT", b), ("NOT", a))
    equiv = check_equivalence(pretty(ast), pretty(contrapositive))
    steps = [
        f"Original statement: {pretty(ast)}",
        f"Contrapositive: {pretty(contrapositive)}",
        "An implication is logically equivalent to its contrapositive (verified by truth table).",
        "Equivalent." if equiv["equivalent"] else "NOT equivalent (this should not happen for a "
        "correctly formed contrapositive - check the input formula).",
    ]
    return {
        "method": "Proof by Contrapositive",
        "result": "Valid (equivalence confirmed)" if equiv["equivalent"] else "Error",
        "steps": steps,
        "contrapositive": pretty(contrapositive),
    }


def run_proof(premises, conclusion, method):
    if method == "resolution":
        return proof_by_resolution(premises, conclusion)
    if method == "truthtable":
        return proof_by_truth_table(premises, conclusion)
    if method == "contrapositive":
        return proof_by_contrapositive(conclusion)
    raise LogicError(f"Unknown proof method '{method}'.")
