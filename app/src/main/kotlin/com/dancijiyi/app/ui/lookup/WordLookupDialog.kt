package com.dancijiyi.app.ui.lookup

import android.app.Dialog
import android.graphics.Color
import android.graphics.drawable.ColorDrawable
import android.view.LayoutInflater
import android.view.KeyEvent
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import android.view.inputmethod.EditorInfo
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.lifecycle.lifecycleScope
import com.dancijiyi.app.R
import com.dancijiyi.app.remote.DictionaryApi
import com.dancijiyi.app.remote.LookupOutcome
import com.dancijiyi.app.remote.LookupResult
import com.dancijiyi.domain.model.WordDraft
import kotlinx.coroutines.launch

/**
 * 在线查词浮层。
 *
 * 为什么不做一个新页面：查词是"临时动作"，查完就回到列表继续看，
 * 用 Dialog 少一次 Activity 跳转，也不会打乱列表的滚动位置。
 *
 * 状态机（三段）：
 * 输入态 → 查询中（进度条 + 按钮禁用）→ 成功（预览卡 + 允许保存）/ 失败（红色提示）
 *
 * 网络与解析都在 [DictionaryApi] 里完成（IO 线程），这里只负责切回主线程更新 UI。
 *
 * @param onSave 用户点「加入词库」时回调，由列表页负责真正写库并给出 Toast
 */
class WordLookupDialog(
    private val activity: ComponentActivity,
    private val onSave: (WordDraft) -> Unit,
) {

    private val dialog = Dialog(activity)

    private lateinit var input: EditText
    private lateinit var btnLookup: Button
    private lateinit var btnSave: Button
    private lateinit var loading: ProgressBar
    private lateinit var status: TextView
    private lateinit var resultBox: LinearLayout
    private lateinit var resultSpelling: TextView
    private lateinit var resultPhonetic: TextView
    private lateinit var resultMeaning: TextView
    private lateinit var resultExample: TextView

    /** 当前已查到、可保存的结果 */
    private var current: LookupResult? = null

    fun show() {
        val content = LayoutInflater.from(activity)
            .inflate(R.layout.dialog_word_lookup, null, false)
        dialog.setContentView(content)

        // 浮层外观：透明底 + 卡片自带圆角；宽度留出左右边距，避免贴边
        dialog.window?.apply {
            setBackgroundDrawable(ColorDrawable(Color.TRANSPARENT))
            val width = (activity.resources.displayMetrics.widthPixels * 0.9f).toInt()
            setLayout(width, WindowManager.LayoutParams.WRAP_CONTENT)
        }

        input = content.findViewById(R.id.lookupInput)
        btnLookup = content.findViewById(R.id.btnLookup)
        btnSave = content.findViewById(R.id.btnSaveWord)
        loading = content.findViewById(R.id.lookupLoading)
        status = content.findViewById(R.id.lookupStatus)
        resultBox = content.findViewById(R.id.lookupResultBox)
        resultSpelling = content.findViewById(R.id.resultSpelling)
        resultPhonetic = content.findViewById(R.id.resultPhonetic)
        resultMeaning = content.findViewById(R.id.resultMeaning)
        resultExample = content.findViewById(R.id.resultExample)

        btnLookup.setOnClickListener { doLookup() }
        content.findViewById<Button>(R.id.btnCloseLookup).setOnClickListener { dialog.dismiss() }
        btnSave.setOnClickListener { save() }

        // 键盘上按「搜索/回车」直接查询：不用先去点按钮，单手操作更顺
        input.setOnEditorActionListener { _, actionId, event ->
            val isSearch = actionId == EditorInfo.IME_ACTION_SEARCH
            val isEnter = event?.keyCode == KeyEvent.KEYCODE_ENTER &&
                event.action == KeyEvent.ACTION_DOWN
            if (isSearch || isEnter) {
                doLookup()
                true
            } else {
                false
            }
        }

        dialog.show()
    }

    private fun doLookup() {
        val word = input.text.toString().trim()
        if (word.isEmpty()) {
            showError("请先输入一个英文单词")
            return
        }
        setLoading(true)
        current = null
        activity.lifecycleScope.launch {
            when (val outcome = DictionaryApi.lookup(word)) {
                is LookupOutcome.Success -> showResult(outcome.result)
                LookupOutcome.NotFound -> showError("词典里没有「$word」，请检查拼写或换个词")
                LookupOutcome.Offline -> showError(
                    "网络不可用。\n查词需要联网；复习、导入、小组件等功能仍然完全离线可用。",
                )
                is LookupOutcome.Failed -> showError("查词失败：${outcome.message}")
            }
            setLoading(false)
        }
    }

    private fun showResult(result: LookupResult) {
        current = result
        status.visibility = View.GONE
        resultBox.visibility = View.VISIBLE
        resultSpelling.text = result.spelling
        resultPhonetic.text = result.phonetic.orEmpty()
        resultPhonetic.visibility = if (result.phonetic.isNullOrBlank()) View.GONE else View.VISIBLE

        // 多条释义拼成多行；没有释义时给占位，避免空白卡
        resultMeaning.text = result.definitions.joinToString("\n").ifBlank { "（该词无释义）" }

        resultExample.text = result.example?.let { "例：$it" }.orEmpty()
        resultExample.visibility = if (result.example.isNullOrBlank()) View.GONE else View.VISIBLE

        btnSave.isEnabled = true
    }

    private fun showError(message: String) {
        resultBox.visibility = View.GONE
        status.text = message
        status.visibility = View.VISIBLE
        btnSave.isEnabled = false
    }

    private fun setLoading(value: Boolean) {
        loading.visibility = if (value) View.VISIBLE else View.GONE
        btnLookup.isEnabled = !value
        btnSave.isEnabled = !value && current != null
    }

    /** 把查词结果转成词条草稿；英文释义作为 meaning，例句一并带上 */
    private fun save() {
        val result = current ?: return
        val draft = WordDraft(
            spelling = result.spelling,
            phonetic = result.phonetic,
            meaning = result.definitions.joinToString("；"),
            example = result.example,
            // 免费词典没有中文翻译，这里留空；用户可在详情页看到英文释义与例句
            exampleTranslation = null,
        )
        onSave(draft)
        dialog.dismiss()
    }

    companion object {
        /** 供布局预览用：拿到一个空根视图 */
        @Suppress("unused")
        fun emptyView(activity: ComponentActivity): View =
            LayoutInflater.from(activity).inflate(R.layout.dialog_word_lookup, null, false).apply {
                layoutParams = ViewGroup.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                )
            }
    }
}
