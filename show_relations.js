// STEP 4 - Join the two trees IN MEMORY and ask your own relation code who is related.
// Run:  node show_relations.js      (nothing is saved to the database)
const fs = require("fs");
const path = require("path");
// uses familyRelations.js from this folder, or from ../server if this folder is inside the project
const here = path.join(__dirname, "familyRelations.js");
const { FamilyTree } = require(fs.existsSync(here) ? here : "../server/familyRelations.js");

const read = (file) => fs.readFileSync(path.join(__dirname, file), "utf8");
const [head, ...lines] = read("families.csv").trim().split(/\r?\n/).map((l) => l.split(","));
const people = lines.map((l) => Object.fromEntries(head.map((h, i) => [h, l[i] || ""])));
const byId = Object.fromEntries(people.map((p) => [p.person_id, p]));

for (const { personA, personB, score } of JSON.parse(read("matches.json"))) {
  const trees = [byId[personA].tree_id, byId[personB].tree_id];
  const same = (id) => (id === personB ? personA : id);      // treat both as one person
  const members = people.filter((p) => trees.includes(p.tree_id));

  const tree = new FamilyTree();
  for (const p of members) if (p.person_id !== personB) tree.addPerson(p.person_id, p.name, p.gender);
  for (const p of members) {
    if (p.father_id) tree.connect(same(p.person_id), "father", same(p.father_id));
    if (p.mother_id) tree.connect(same(p.person_id), "mother", same(p.mother_id));
  }

  // the youngest person in each tree is the user in this small example
  const user = (t) => members.filter((p) => p.tree_id === t).sort((a, b) => b.birth_year - a.birth_year)[0];
  const [u1, u2] = trees.map(user);
  const say = (me, other) => {
    const r = tree.relation(same(me.person_id), same(other.person_id));
    const side = r.side ? ` (${r.side})` : "";
    console.log(`  ${me.name} sees: "${other.name} might be your ${r.label.replace("1st", "first")}${side}"`);
  };

  console.log(`\n${score}% match: ${byId[personA].name} (${trees[0]}) and ${byId[personB].name} (${trees[1]}) may be the same person`);
  say(u1, u2);
  say(u2, u1);
}
