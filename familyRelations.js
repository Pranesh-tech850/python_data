/**
 * familyRelations.js
 * =====================================================================
 * Family tree where users CONNECT to each other with a relation word,
 * from either side, in any order:
 *
 *    Ravi     connects Parvathi as "sister"
 *    Parvathi connects Ravi     as "brother"   (same fact -> merged, no duplicate)
 *    Priya    connects Rohit    as "husband's cousin"
 *    Arjun    connects Vijay    as "dada" / "chacha" / "father's brother" ...
 *
 * Internally everything is reduced to 3 base links: parent, child, spouse.
 * Unknown in-between people (e.g. the parents two siblings share, or the
 * uncle behind a cousin) are created as hidden placeholders and are MERGED
 * automatically when the real person joins later.
 *
 * Then any person's relation to anyone else (any degree, blood or in-law)
 * is computed from the graph.
 *
 * STORAGE (DB):
 *    people:      { id, name, gender: 'M' | 'F' }
 *    connections: { fromId, relation, toId }  ->  "toId is fromId's <relation>"
 * =====================================================================
 */

// ---------------------------------------------------------------------
// Relation words
// ---------------------------------------------------------------------

// The 12 base steps everything is built from
const STEPS = {
  father: { type: 'parent', g: 'M' }, mother: { type: 'parent', g: 'F' }, parent: { type: 'parent' },
  son: { type: 'child', g: 'M' }, daughter: { type: 'child', g: 'F' }, child: { type: 'child' },
  brother: { type: 'sibling', g: 'M' }, sister: { type: 'sibling', g: 'F' }, sibling: { type: 'sibling' },
  husband: { type: 'spouse', g: 'M' }, wife: { type: 'spouse', g: 'F' }, spouse: { type: 'spouse' },
};

// Any word -> chain of base steps. Add your own freely.
const ALIASES = {
  // English
  dad: 'father', mom: 'mother', mum: 'mother',
  grandfather: "parent's father", grandmother: "parent's mother", grandparent: "parent's parent",
  'great-grandfather': "parent's parent's father", 'great-grandmother': "parent's parent's mother",
  grandson: "child's son", granddaughter: "child's daughter", grandchild: "child's child",
  'great-grandson': "child's child's son", 'great-granddaughter': "child's child's daughter",
  uncle: "parent's brother", aunt: "parent's sister",
  nephew: "sibling's son", niece: "sibling's daughter",
  cousin: "parent's sibling's child",
  'second cousin': "parent's parent's sibling's child's child",
  'father-in-law': "spouse's father", 'mother-in-law': "spouse's mother",
  'son-in-law': "daughter's husband", 'daughter-in-law': "son's wife",
  'co-brother': "wife's sister's husband", 'co-sister': "husband's brother's wife",
  'elder brother': 'brother', 'younger brother': 'brother',
  'elder sister': 'sister', 'younger sister': 'sister',
  // Hindi / Indian
  papa: 'father', pitaji: 'father', maa: 'mother', mummy: 'mother',
  bhai: 'brother', bhaiya: 'brother', behen: 'sister', didi: 'sister',
  beta: 'son', beti: 'daughter', pati: 'husband', patni: 'wife',
  dada: "father's father", dadi: "father's mother", nana: "mother's father", nani: "mother's mother",
  chacha: "father's brother", tau: "father's brother", bua: "father's sister",
  chachi: "father's brother's wife", tai: "father's brother's wife", fufa: "father's sister's husband",
  mama: "mother's brother", mami: "mother's brother's wife",
  mausi: "mother's sister", mausa: "mother's sister's husband",
  bhatija: "brother's son", bhatiji: "brother's daughter",
  bhanja: "sister's son", bhanji: "sister's daughter",
  pota: "son's son", poti: "son's daughter", nati: "daughter's son", natin: "daughter's daughter",
  sasur: "spouse's father", saas: "spouse's mother",
  bahu: "son's wife", damad: "daughter's husband",
  bhabhi: "brother's wife", jija: "sister's husband", jijaji: "sister's husband",
  devar: "husband's brother", jeth: "husband's brother", nanad: "husband's sister",
  nandoi: "husband's sister's husband",
  devrani: "husband's brother's wife", jethani: "husband's brother's wife",
  saala: "wife's brother", saali: "wife's sister", sadhu: "wife's sister's husband",
  samdhi: "child's spouse's father", samdhan: "child's spouse's mother",
};

// Words that mean two different things -> ask user to be specific
const AMBIGUOUS = {
  'brother-in-law': ["spouse's brother", "sister's husband", "wife's sister's husband"],
  'sister-in-law': ["spouse's sister", "brother's wife", "husband's brother's wife"],
};

function parseRelation(rel) {
  const s = String(rel).trim().toLowerCase().replace(/’/g, "'").replace(/^my /, '').replace(/\s+/g, ' ');
  if (AMBIGUOUS[s]) throw new Error(`"${rel}" is ambiguous, use one of: ${AMBIGUOUS[s].join(' | ')}`);
  if (ALIASES[s]) return parseRelation(ALIASES[s]);
  if (STEPS[s]) return [STEPS[s]];
  const parts = s.split("'s ");
  if (parts.length === 1) throw new Error(`Unknown relation "${rel}"`);
  return parts.flatMap(parseRelation);   // "father's brother's son" -> 3 steps
}

// ---------------------------------------------------------------------
// The tree
// ---------------------------------------------------------------------

class FamilyTree {
  constructor() {
    this.people = new Map();     // id -> person
    this.alias = new Map();      // merged placeholder id -> real id
    this.conflicts = [];         // problems found while connecting
    this._ph = 0;
  }

  /**
   * Build from DB.
   *  people:      [{ id, name, gender, fatherId?, motherId?, spouseIds? }]
   *  connections: [{ fromId, relation, toId }]   (both directions allowed, duplicates fine)
   */
  static fromData(people, connections = []) {
    const t = new FamilyTree();
    for (const m of people) t.addPerson(m.id, m.name, m.gender);
    for (const m of people) {
      t.#safe(() => {
        if (m.fatherId != null) t.connect(m.id, 'father', m.fatherId);
        if (m.motherId != null) t.connect(m.id, 'mother', m.motherId);
        for (const s of m.spouseIds || []) t.connect(m.id, 'spouse', s);
      });
    }
    for (const c of connections) t.connect(c.fromId, c.relation, c.toId);
    return t;
  }

  addPerson(id, name, gender, hidden = false) {
    if (!this.people.has(id)) {
      this.people.set(id, { id, name, gender, hidden,
        parents: new Set(), children: new Set(), spouses: new Set() });
    }
    return this;
  }

  /**
   * MAIN API: "toId is fromId's <relation>".
   * Works from either side, in any order, repeated or not.
   * Returns { ok, warning?, error? }
   */
  connect(fromId, relation, toId, { verify = true } = {}) {
    try {
      const steps = parseRelation(relation);
      const from = this.resolve(fromId), to = this.resolve(toId);
      this.#get(from); this.#get(to);
      if (from === to) throw new Error('cannot connect a person to themselves');
      this.#applySteps(from, steps, to);

      if (verify) {
        const expected = FamilyTree.#expectedLabel(steps, this.#get(to).gender);
        const actual = this.relation(fromId, toId).label;
        if (expected !== actual) {
          const warning = `${this.#name(fromId)} says ${this.#name(toId)} is "${relation}" (${expected}), but the tree says ${actual}`;
          this.conflicts.push({ fromId, relation, toId, warning });
          return { ok: false, warning };
        }
      }
      return { ok: true };
    } catch (e) {
      this.conflicts.push({ fromId, relation, toId, error: e.message });
      return { ok: false, error: e.message };
    }
  }

  // Short-hands (same as connect)
  addParent(childId, parentId) { this.connect(childId, 'parent', parentId); return this; }
  addSpouse(a, b) { this.connect(a, 'spouse', b); return this; }
  addRelative(fromId, relation, person) {
    this.addPerson(person.id, person.name, person.gender);
    this.connect(fromId, relation, person.id);
    return this;
  }

  resolve(id) {
    while (this.alias.has(id)) id = this.alias.get(id);
    return id;
  }

  // ----------------- building the graph -----------------

  #applySteps(from, steps, to) {
    let cur = from;
    steps.forEach((step, i) => {
      const last = i === steps.length - 1;
      const next = last ? this.resolve(to) : this.#findOrCreate(cur, step);
      this.#link(cur, step, next);
      cur = this.resolve(next);
    });
  }

  // For in-between people: reuse the existing one if it's clear, else make a placeholder
  #findOrCreate(cur, step) {
    const P = this.#get(cur);
    const fits = q => !step.g || !q.gender || q.gender === step.g;
    if (step.type === 'parent') {
      const ps = [...P.parents].map(id => this.#get(id));
      const exact = ps.filter(q => step.g ? q.gender === step.g : true);
      if (exact.length === 1) return exact[0].id;
      if (!step.g && ps.length > 1) throw new Error(`"parent" is ambiguous for ${P.name}; say father's ... or mother's ...`);
      const unknown = ps.find(q => q.hidden && !q.gender);
      if (unknown && ps.length === 2) return unknown.id;
      return this.#placeholder(step.g);
    }
    let candidates = [];
    if (step.type === 'spouse') candidates = [...P.spouses];
    if (step.type === 'child') candidates = [...P.children];
    if (step.type === 'sibling') candidates = this.#siblings(cur);
    candidates = candidates.map(id => this.#get(id)).filter(fits);
    if (candidates.length === 1) return candidates[0].id;   // exactly one -> it's them
    return this.#placeholder(step.g);
  }

  #link(a, step, b) {
    const B = this.#get(b);
    if (step.g) {
      if (!B.gender) B.gender = step.g;
      else if (B.gender !== step.g) throw new Error(`${B.name}'s gender doesn't match "${Object.keys(STEPS).find(k => STEPS[k] === step)}"`);
    }
    if (step.type === 'parent') this.#addParent(a, b);
    else if (step.type === 'child') this.#addParent(b, a);
    else if (step.type === 'spouse') this.#addSpouse(a, b);
    else this.#makeSiblings(a, b);
  }

  #addParent(childId, parentId) {
    const c = this.resolve(childId), p = this.resolve(parentId);
    const C = this.#get(c), P = this.#get(p);
    if (C.parents.has(p)) return;
    if (this.ancestors(p).has(c)) throw new Error(`${P.name} can't be ${C.name}'s parent (creates a loop)`);

    // A person has one father + one mother. Same slot -> merge placeholder, or conflict.
    const full = C.parents.size >= 2;
    const existing = [...C.parents].map(id => this.#get(id));
    const sameSlot = existing.filter(q =>
      (q.gender && P.gender && q.gender === P.gender) || (full && (!q.gender || !P.gender)));
    sameSlot.sort((x, y) => y.hidden - x.hidden);
    const match = sameSlot[0];
    if (match) {
      if (match.hidden) return this.#merge(match.id, p);
      if (P.hidden) return this.#merge(p, match.id);
      throw new Error(`${C.name} already has ${match.name} as ${match.gender === 'F' ? 'mother' : 'father'}, can't add ${P.name}`);
    }
    if (full) throw new Error(`${C.name} already has two parents`);
    C.parents.add(p); P.children.add(c);
  }

  #addSpouse(aId, bId) {
    const a = this.resolve(aId), b = this.resolve(bId);
    if (a === b) return;
    const A = this.#get(a), B = this.#get(b);
    if (A.spouses.has(b)) return;
    // A placeholder spouse is replaced by the real one
    for (const [X, Y] of [[A, B], [B, A]]) {
      const ph = [...X.spouses].map(id => this.#get(id))
        .find(s => s.hidden && (!s.gender || !Y.gender || s.gender === Y.gender));
      if (ph) return Y.hidden ? this.#merge(Y.id, ph.id) : this.#merge(ph.id, Y.id);
    }
    A.spouses.add(b); B.spouses.add(a);
  }

  #makeSiblings(aId, bId) {
    const a = this.resolve(aId), b = this.resolve(bId);
    if (a === b) throw new Error('a person cannot be their own sibling');
    if (!this.#get(a).parents.size && !this.#get(b).parents.size) {
      const f = this.#placeholder('M'), m = this.#placeholder('F');   // hidden shared parents
      this.#addSpouse(f, m);
      this.#addParent(a, f); this.#addParent(a, m);
    }
    for (const p of [...this.#get(this.resolve(a)).parents]) this.#addParent(b, p);
    for (const p of [...this.#get(this.resolve(b)).parents]) this.#addParent(a, p);
  }

  // Replace placeholder `from` with `into` everywhere (recursive: their parents merge too)
  #merge(from, into) {
    from = this.resolve(from); into = this.resolve(into);
    if (from === into) return;
    const A = this.people.get(from), B = this.#get(into);
    if (A.gender && B.gender && A.gender !== B.gender) throw new Error(`gender mismatch merging into ${B.name}`);
    if (!B.gender) B.gender = A.gender;

    const parents = [...A.parents], children = [...A.children], spouses = [...A.spouses];
    for (const p of parents) this.people.get(p)?.children.delete(from);
    for (const c of children) this.people.get(c)?.parents.delete(from);
    for (const s of spouses) this.people.get(s)?.spouses.delete(from);
    this.people.delete(from);
    this.alias.set(from, into);

    for (const s of spouses) this.#addSpouse(into, s);
    for (const c of children) this.#addParent(c, into);
    for (const p of parents) this.#addParent(into, p);
  }

  #placeholder(gender) {
    const id = `_ph${++this._ph}`;
    this.addPerson(id, 'Unknown', gender, true);
    return id;
  }

  #siblings(id) {
    const P = this.#get(id), out = new Set();
    for (const par of P.parents) for (const c of this.#get(par).children) if (c !== P.id) out.add(c);
    return [...out];
  }

  #get(id) {
    const p = this.people.get(this.resolve(id));
    if (!p) throw new Error(`Unknown person: ${id}`);
    return p;
  }
  #name(id) { return this.people.get(this.resolve(id))?.name ?? id; }
  #safe(fn) { try { fn(); } catch (e) { this.conflicts.push({ error: e.message }); } }

  // What label should a relation word produce? (built on a tiny scratch tree)
  static #expectedLabel(steps, targetGender) {
    const t = new FamilyTree();
    t.addPerson('a', '', undefined).addPerson('b', '', targetGender);
    t.#applySteps('a', steps, 'b');
    return t.relation('a', 'b').label;
  }

  // ----------------- computing relations -----------------

  ancestors(id) {
    id = this.resolve(id);
    const result = new Map([[id, { depth: 0, via: null }]]);
    const queue = [id];
    while (queue.length) {
      const cur = queue.shift();
      const { depth, via } = result.get(cur);
      for (const par of this.#get(cur).parents) {
        if (!result.has(par)) {
          result.set(par, { depth: depth + 1, via: depth === 0 ? par : via });
          queue.push(par);
        }
      }
    }
    return result;
  }

  blood(a, b) {
    const ancA = this.ancestors(a), ancB = this.ancestors(b);
    let best = null;
    for (const [anc, ia] of ancA) {
      const ib = ancB.get(anc);
      if (!ib) continue;
      const total = ia.depth + ib.depth;
      if (!best || total < best.total || (total === best.total && ia.depth < best.up)) {
        best = { total, up: ia.depth, down: ib.depth, via: ia.via };
      }
    }
    if (!best) return null;
    let half = false;
    if (best.up === 1 && best.down === 1) {
      const pa = this.#get(a).parents, pb = this.#get(b).parents;
      const shared = [...pa].filter(x => pb.has(x)).length;
      half = shared === 1 && pa.size > 1 && pb.size > 1;
    }
    let side = null;
    if (best.up >= 2 && best.via) {
      const g = this.#get(best.via).gender;
      side = g === 'M' ? 'paternal' : g === 'F' ? 'maternal' : null;
    }
    return { up: best.up, down: best.down, half, side };
  }

  /** What is target to viewer? */
  relation(viewerId, targetId) {
    viewerId = this.resolve(viewerId); targetId = this.resolve(targetId);
    const V = this.#get(viewerId), T = this.#get(targetId);
    const g = T.gender;
    if (viewerId === targetId) return { label: 'self', kind: 'self' };

    const b = this.blood(viewerId, targetId);
    if (b) return { label: bloodTerm(b.up, b.down, g, b.half), kind: 'blood', ...b };

    if (V.spouses.has(targetId)) return { label: pick(g, 'husband', 'wife', 'spouse'), kind: 'spouse' };

    const options = [];
    for (const s of V.spouses) {
      const r = this.blood(s, targetId);
      if (r) options.push({ type: 'prefix', r, cost: r.up + r.down + 1 });
    }
    for (const s of T.spouses) {
      const r = this.blood(viewerId, s);
      if (r) options.push({ type: 'suffix', r, cost: r.up + r.down + 1 });
    }
    for (const s1 of V.spouses) for (const s2 of T.spouses) {
      const r = this.blood(s1, s2);
      const sameSex = !!this.#get(s1).gender && this.#get(s1).gender === this.#get(s2).gender;
      if (r) options.push({ type: 'both', r: { ...r, sameSex }, cost: r.up + r.down + 2 });
    }
    if (options.length) {
      options.sort((x, y) => x.cost - y.cost);
      const { type, r } = options[0];
      return { label: marriageTerm(type, r, g), kind: `in-law:${type}`, up: r.up, down: r.down };
    }

    for (const c of V.children) for (const cs of this.#get(c).spouses) {
      if (this.#get(cs).parents.has(targetId)) {
        return { label: pick(g, 'co-father-in-law', 'co-mother-in-law', 'co-parent-in-law'), kind: 'co-in-law' };
      }
    }

    const chain = this.#chain(viewerId, targetId);
    if (chain) return { label: chain, kind: 'extended' };
    return { label: 'not related', kind: 'none' };
  }

  /** Suggestions list for the logged-in user (placeholders hidden). */
  relationsFor(viewerId) {
    const v = this.resolve(viewerId);
    return [...this.people.values()]
      .filter(p => p.id !== v && !p.hidden)
      .map(p => ({ id: p.id, name: p.name, ...this.relation(v, p.id) }));
  }

  /** Base links to save back to DB (placeholders included so nothing is lost). */
  toData() {
    return [...this.people.values()].map(p => ({
      id: p.id, name: p.name, gender: p.gender, hidden: p.hidden,
      parentIds: [...p.parents], spouseIds: [...p.spouses],
    }));
  }

  #chain(from, to) {
    const prev = new Map([[from, null]]);
    const queue = [from];
    while (queue.length) {
      const cur = queue.shift();
      if (cur === to) break;
      const p = this.#get(cur);
      const next = [
        ...[...p.parents].map(n => [n, 'U']),
        ...[...p.children].map(n => [n, 'D']),
        ...[...p.spouses].map(n => [n, 'S']),
      ];
      for (const [n, step] of next) if (!prev.has(n)) { prev.set(n, { from: cur, step }); queue.push(n); }
    }
    if (!prev.has(to)) return null;
    const path = [];
    for (let cur = to; prev.get(cur); cur = prev.get(cur).from) path.unshift({ id: cur, step: prev.get(cur).step });
    const parts = [];
    let i = 0;
    while (i < path.length) {
      if (path[i].step === 'S') { parts.push(pick(this.#get(path[i].id).gender, 'husband', 'wife', 'spouse')); i++; continue; }
      let up = 0, down = 0;
      while (i < path.length && path[i].step === 'U' && down === 0) { up++; i++; }
      while (i < path.length && path[i].step === 'D') { down++; i++; }
      parts.push(bloodTerm(up, down, this.#get(path[i - 1].id).gender, false));
    }
    return parts.map((p, k) => (k < parts.length - 1 ? `${p}'s` : p)).join(' ');
  }
}

// ---------------------------------------------------------------------
// Naming
// ---------------------------------------------------------------------

const pick = (g, m, f, n) => (g === 'M' ? m : g === 'F' ? f : n);
const greats = k => 'great-'.repeat(Math.max(0, k));
const ordinal = n => { const s = ['th', 'st', 'nd', 'rd'], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); };
const times = n => ({ 1: 'once', 2: 'twice', 3: 'thrice' }[n] || `${n} times`);

function bloodTerm(up, down, g, half = false) {
  if (up === 0 && down === 0) return 'self';
  if (down === 0) { const b = pick(g, 'father', 'mother', 'parent'); return up === 1 ? b : `${greats(up - 2)}grand${b}`; }
  if (up === 0) { const b = pick(g, 'son', 'daughter', 'child'); return down === 1 ? b : `${greats(down - 2)}grand${b}`; }
  if (up === 1 && down === 1) return (half ? 'half-' : '') + pick(g, 'brother', 'sister', 'sibling');
  if (up === 1) { const b = pick(g, 'nephew', 'niece', 'nephew/niece'); return down === 2 ? b : `${greats(down - 3)}grand${b}`; }
  if (down === 1) { const b = pick(g, 'uncle', 'aunt', 'uncle/aunt'); return up === 2 ? b : `${greats(up - 3)}grand${b}`; }
  const degree = Math.min(up, down) - 1, removed = Math.abs(up - down);
  return `${ordinal(degree)} cousin${removed ? ` ${times(removed)} removed` : ''}`;
}

const stepOf = base => (/^(grand|great)/.test(base) ? `step-${base}` : `step${base}`);

function marriageTerm(type, { up, down, half, sameSex }, g) {
  const base = bloodTerm(up, down, g, half);
  if (type === 'prefix') return up === 0 ? stepOf(base) : `${base}-in-law`;
  if (type === 'suffix') {
    if (down === 0) return stepOf(base);
    if (up === 0) return `${base}-in-law`;
    if (up === 1 && down === 1) return pick(g, 'brother-in-law', 'sister-in-law', 'sibling-in-law');
    if (down === 1) return `${base} (by marriage)`;
    return `${base}-in-law`;
  }
  if (up === 1 && down === 1) {
    // wife's sister's husband = co-brother, husband's brother's wife = co-sister
    // wife's brother's wife / husband's sister's husband = sister-/brother-in-law
    return sameSex ? pick(g, 'co-brother', 'co-sister', 'co-sibling-in-law')
                   : pick(g, 'brother-in-law', 'sister-in-law', 'sibling-in-law');
  }
  if (down === 0) return `${stepOf(base)}-in-law`;
  return `${base}-in-law (by marriage)`;
}

module.exports = { FamilyTree, bloodTerm, parseRelation, ALIASES };
