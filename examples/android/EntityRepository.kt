package org.pmkb.example

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import java.io.File

/**
 * مثال تكامل Android (Kotlin) مع قاعدة بيانات موسوعة الطب النبوي (SQLite).
 *
 * 1) انسخ `data/exports/public/pmkb_public.sqlite` (أو النسخة الكاملة للاستخدام الداخلي)
 *    إلى `app/src/main/assets/pmkb.sqlite`. ملاحظة: حجم القاعدة قد يزيد على 10MB؛
 *    استخدم `android { aaptOptions { noCompress("sqlite") } }` أو تقسيم الأصول/تنزيلها.
 * 2) عند أول تشغيل تُنسخ من assets إلى `databases/pmkb.sqlite` (لأن SQLite يحتاج ملفاً قابلاً للفتح).
 * 3) الاستعلامات للقراءة فقط؛ كل النصوص العربية UTF-8.
 */
data class EntitySummary(
    val entityId: String,
    val nameAr: String,
    val entityType: String,
    val categoryId: String,
    val mentions: Int,
)

data class ClaimRow(val claimType: String, val attributedTo: String?, val page: Int, val text: String)

class EntityRepository(private val context: Context) {

    private val db: SQLiteDatabase by lazy {
        val target = context.getDatabasePath("pmkb.sqlite")
        if (!target.exists()) {
            target.parentFile?.mkdirs()
            context.assets.open("pmkb.sqlite").use { input ->
                File(target.path).outputStream().use { output -> input.copyTo(output) }
            }
        }
        SQLiteDatabase.openDatabase(target.path, null, SQLiteDatabase.OPEN_READONLY)
    }

    fun entity(entityId: String): EntitySummary? =
        db.rawQuery(
            "SELECT entity_id, name_ar, entity_type, category_id, mentions FROM entities WHERE entity_id = ?",
            arrayOf(entityId)
        ).use { c ->
            if (!c.moveToFirst()) return null
            EntitySummary(c.getString(0), c.getString(1), c.getString(2), c.getString(3), c.getInt(4))
        }

    fun cardSummary(entityId: String): String? =
        db.rawQuery("SELECT summary_ar FROM knowledge_cards WHERE entity_id = ?", arrayOf(entityId)).use { c ->
            if (c.moveToFirst()) c.getString(0) else null
        }

    /** يعيد الجمل المنسوبة للمؤلف/النقل فقط (بدون الأحاديث/الآيات) مع الصفحة. */
    fun authorClaims(entityId: String, limit: Int = 10): List<ClaimRow> {
        val out = ArrayList<ClaimRow>()
        db.rawQuery(
            """
            SELECT c.claim_type, c.attributed_to, c.source_page, c.claim_text
            FROM claim_entities ce JOIN claims c ON c.claim_id = ce.claim_id
            WHERE ce.entity_id = ? AND c.claim_type IN ('author_statement','quoted_other','transmitted_experience','author_inference')
            ORDER BY c.page_number LIMIT ?
            """.trimIndent(),
            arrayOf(entityId, limit.toString())
        ).use { c ->
            while (c.moveToNext()) out.add(ClaimRow(c.getString(0), c.getString(1), c.getInt(2), c.getString(3)))
        }
        return out
    }

    /** بحث FTS5 عربي مطبع: مرّر الاستعلام بعد التطبيع (أو استخدم normalize في التطبيق). */
    fun searchFts(normalizedQuery: String, limit: Int = 10): List<Pair<String, String>> {
        val match = normalizedQuery.trim().split(" ").filter { it.isNotEmpty() }
            .joinToString(" AND ") { "\"$it\"*" }
        val out = ArrayList<Pair<String, String>>()
        db.rawQuery(
            """
            SELECT d.kind || ':' || COALESCE(NULLIF(d.title,''), d.ref_id),
                   snippet(search_fts, 1, '[', ']', '…', 12)
            FROM search_fts JOIN search_docs d ON d.doc_id = search_fts.rowid
            WHERE search_fts MATCH ? ORDER BY rank LIMIT ?
            """.trimIndent(),
            arrayOf(match, limit.toString())
        ).use { c -> while (c.moveToNext()) out.add(c.getString(0) to c.getString(1)) }
        return out
    }

    fun close() = db.close()
}
