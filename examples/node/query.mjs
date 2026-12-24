// Example: query the knowledge base from Node.js (>= 22.5) with the built-in node:sqlite module.
// Usage: node examples/node/query.mjs [entity_id]
import { DatabaseSync } from "node:sqlite";
import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
let dbPath = path.join(root, "data", "database", "pmkb.sqlite");
if (!existsSync(dbPath)) dbPath = path.join(root, "data", "exports", "public", "pmkb_public.sqlite");
if (!existsSync(dbPath)) {
  console.error("Database not found. Run: python -m pmkb build-db (or use data/exports/public).");
  process.exit(1);
}
const entityId = process.argv[2] || "black_seed";
const db = new DatabaseSync(dbPath, { readOnly: true });

const ent = db.prepare("SELECT * FROM entities WHERE entity_id = ?").get(entityId);
if (!ent) { console.log("not found:", entityId); process.exit(0); }
console.log(`■ ${ent.name_ar} (${entityId}) — ${ent.entity_type} / ${ent.category_id}`);

const aliases = db.prepare("SELECT alias FROM entity_aliases WHERE entity_id = ? ORDER BY is_primary DESC").all(entityId);
console.log("  aliases:", aliases.map((a) => a.alias).join(", "));

if (ent.scientific_name) {
  const tax = db.prepare("SELECT * FROM taxonomy_verifications WHERE entity_id = ?").get(entityId);
  if (tax) {
    console.log(`  scientific name: ${ent.scientific_name} [historical-ID confidence: ${ent.scientific_name_status}]`);
    console.log(`  external verification: ${tax.verification_status} -> ${tax.accepted_name} (${tax.rank}, ${tax.family})`);
    const links = [];
    if (tax.gbif_usage_key) links.push(`GBIF ${tax.gbif_usage_key} (${tax.gbif_match_type}/${tax.gbif_taxon_status})`);
    if (tax.inat_taxon_id) links.push(`iNaturalist ${tax.inat_taxon_id}`);
    if (tax.pubchem_cid) links.push(`PubChem CID ${tax.pubchem_cid} (${tax.molecular_formula})`);
    console.log("  verification sources:", links.join(" · ") || "—");
  }
}

const card = db.prepare("SELECT * FROM knowledge_cards WHERE entity_id = ?").get(entityId);
if (card) console.log(`  card ${card.card_id}: ${card.summary_ar}`);

const pages = db.prepare("SELECT DISTINCT page_number FROM entity_mentions WHERE entity_id = ? ORDER BY 1").all(entityId);
console.log(`  pages (${pages.length}):`, pages.slice(0, 20).map((p) => p.page_number).join(", "));

const passages = db.prepare(`
  SELECT p.passage_id, p.page_number, substr(p.text, 1, 160) AS text
  FROM entity_mentions m JOIN passages p ON p.passage_id = m.passage_id
  WHERE m.entity_id = ? GROUP BY p.passage_id ORDER BY p.order_index LIMIT 3`).all(entityId);
for (const p of passages) console.log(`   - [${p.passage_id} p${p.page_number}] ${p.text}`);

const imgs = db.prepare(`
  SELECT i.file_path, i.license, i.author, i.source_page_url
  FROM entity_images ei JOIN images i ON i.image_id = ei.image_id
  WHERE ei.entity_id = ? AND i.publication_status = 'publishable'`).all(entityId);
for (const im of imgs) console.log(`  image: ${im.file_path} | ${im.license} | ${im.author} | ${im.source_page_url}`);

// Arabic-normalised search through the FTS5 index
const q = "الحبة السوداء";
const hits = db.prepare(`
  SELECT d.kind, d.ref_id, d.title, snippet(search_fts, 1, '⟦', '⟧', '…', 10) AS snippet
  FROM search_fts JOIN search_docs d ON d.doc_id = search_fts.rowid
  WHERE search_fts MATCH ? ORDER BY rank LIMIT 5`).all(`"الحبه"* AND "السودا"*`);
console.log(`\nsearch "${q}": ${hits.length} hit(s)`);
for (const h of hits) console.log(`  [${h.kind}] ${h.title || h.ref_id}: ${h.snippet}`);
db.close();
