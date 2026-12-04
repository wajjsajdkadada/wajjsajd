package com.dancijiyi.app.remote

import android.util.Log
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.BufferedReader
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.net.UnknownHostException

/** 在线查词的结果（已归一化成 App 需要的字段） */
data class LookupResult(
    val spelling: String,
    val phonetic: String?,
    /** 英文释义，可能多条（不同词性），已拼成 "v. do something" 形式 */
    val definitions: List<String>,
    /** 例句（可能没有） */
    val example: String?,
)

/** 查词结果四态：成功 / 查不到 / 断网 / 其它失败 */
sealed interface LookupOutcome {
    data class Success(val result: LookupResult) : LookupOutcome
    data object NotFound : LookupOutcome
    data object Offline : LookupOutcome
    data class Failed(val message: String) : LookupOutcome
}

/**
 * 免费在线词典客户端。
 *
 * 为什么选 https://dictionaryapi.dev：
 * - **不需要 API Key**（这一点很关键：把收费 API 的 Key 打进 APK 会被反编译盗用）；
 * - 返回音标 + 英文释义 + 例句，正好对上我们 `word` 表的 phonetic/example 字段；
 * - 只有英文释义（没有中文），这是它的限制，见 docs 说明。
 *
 * 实现上刻意不引第三方网络库（OkHttp/Retrofit）：一次 GET + 手写 JSON 解析，
 * 用 Android 内置的 HttpURLConnection 与 org.json 就够，少 1.5MB 依赖。
 *
 * 线程：全部跑在 IO 调度器；调用方（Dialog）负责把结果切回主线程更新界面。
 */
object DictionaryApi {

    private const val TAG = "DictionaryApi"
    private const val BASE_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/"
    private const val CONNECT_TIMEOUT_MS = 6_000
    private const val READ_TIMEOUT_MS = 6_000

    /** 最多保留几条释义（多了在详情页显示不下） */
    private const val MAX_DEFINITIONS = 3

    suspend fun lookup(rawWord: String): LookupOutcome = withContext(Dispatchers.IO) {
        val word = rawWord.trim().lowercase()
        if (word.isEmpty()) return@withContext LookupOutcome.Failed("请输入要查的单词")

        // 只允许字母与连字符：既避免非法请求，也避免把奇怪字符塞进 URL
        if (!word.all { it in 'a'..'z' || it == '-' || it == ' ' }) {
            return@withContext LookupOutcome.Failed("只支持英文单词")
        }

        val url = URL(BASE_URL + URLEncoder.encode(word, "UTF-8"))
        var connection: HttpURLConnection? = null
        try {
            connection = (url.openConnection() as HttpURLConnection).apply {
                requestMethod = "GET"
                connectTimeout = CONNECT_TIMEOUT_MS
                readTimeout = READ_TIMEOUT_MS
                setRequestProperty("Accept", "application/json")
            }

            when (val code = connection.responseCode) {
                HttpURLConnection.HTTP_OK -> {
                    val body = connection.inputStream.bufferedReader().use(BufferedReader::readText)
                    parse(word, body)
                }

                // 404 = 词典里没有这个词（拼写错或太生僻），与"网络问题"要分开提示
                HttpURLConnection.HTTP_NOT_FOUND -> LookupOutcome.NotFound

                else -> {
                    Log.w(TAG, "查词失败 HTTP $code")
                    LookupOutcome.Failed("服务暂时不可用（HTTP $code）")
                }
            }
        } catch (e: UnknownHostException) {
            // 断网/域名解析失败：这是"离线"场景，要明确告诉用户而不是报技术错误
            Log.w(TAG, "无网络：${e.message}")
            LookupOutcome.Offline
        } catch (e: Exception) {
            Log.e(TAG, "查词异常", e)
            LookupOutcome.Failed(e.message ?: e::class.java.simpleName)
        } finally {
            connection?.disconnect()
        }
    }

    /**
     * 解析 dictionaryapi.dev 的响应。
     *
     * 响应结构（数组，取第 0 条）：
     * [{ "word": "serendipity", "phonetic": "/.../",
     *    "phonetics": [{"text": "/.../"}],
     *    "meanings": [{"partOfSpeech": "noun",
     *                  "definitions": [{"definition": "...", "example": "..."}]}] }]
     */
    private fun parse(word: String, body: String): LookupOutcome {
        val array = JSONArray(body)
        if (array.length() == 0) return LookupOutcome.NotFound
        val entry = array.getJSONObject(0)

        val spelling = entry.optString("word").ifBlank { word }

        // 音标：优先 entry.phonetic，其次 phonetics[].text（有的词只有后者）
        val phonetic = entry.optString("phonetic").ifBlank {
            entry.optJSONArray("phonetics")
                ?.let { phonetics ->
                    (0 until phonetics.length())
                        .mapNotNull { phonetics.optJSONObject(it)?.optString("text") }
                        .firstOrNull { it.isNotBlank() }
                }
                .orEmpty()
        }.ifBlank { null }

        val definitions = mutableListOf<String>()
        var example: String? = null
        val meanings = entry.optJSONArray("meanings")
        if (meanings != null) {
            for (i in 0 until meanings.length()) {
                val meaning = meanings.optJSONObject(i) ?: continue
                val pos = meaning.optString("partOfSpeech")
                val defs = meaning.optJSONArray("definitions") ?: continue
                for (j in 0 until defs.length()) {
                    val def = defs.optJSONObject(j) ?: continue
                    val text = def.optString("definition").trim()
                    if (text.isNotEmpty() && definitions.size < MAX_DEFINITIONS) {
                        definitions += if (pos.isNotEmpty()) "$pos. $text" else text
                    }
                    // 例句取第一个非空的
                    if (example.isNullOrBlank()) {
                        val ex = def.optString("example").trim()
                        if (ex.isNotEmpty()) example = ex
                    }
                }
            }
        }

        if (definitions.isEmpty()) return LookupOutcome.NotFound
        return LookupOutcome.Success(
            LookupResult(spelling = spelling, phonetic = phonetic, definitions = definitions, example = example),
        )
    }

    /** 仅供测试/调试：把 JSON 字符串直接喂给解析器 */
    internal fun parseForTest(word: String, body: String): LookupOutcome = parse(word, body)

    @Suppress("unused")
    private fun JSONObject.optStringSafe(key: String): String? =
        optString(key).takeIf { it.isNotBlank() }
}
