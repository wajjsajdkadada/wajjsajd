package com.dancijiyi.app.ui.wordbook

import android.content.Intent
import android.os.Bundle
import android.text.InputType
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import android.widget.Toast
import androidx.activity.viewModels
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import com.dancijiyi.app.DanCiJiYiApp
import com.dancijiyi.app.R
import com.dancijiyi.app.ui.BaseActivity
import com.dancijiyi.app.ui.wordlist.WordListActivity
import com.dancijiyi.domain.model.WordbookWithStats
import kotlinx.coroutines.launch

/**
 * 词库管理页：列出全部词库（含已归档），支持新建 / 切换 / 重命名 / 归档 / 恢复 / 彻底删除。
 *
 * 「切换」= 打开该词库的单词列表（WordListActivity 支持 EXTRA_BOOK_ID）。
 * 「彻底删除」只对已归档词库开放（与数据层 purgeWordbook 的规则一致），删前二次确认。
 */
class WordbookManageActivity : BaseActivity() {

    private val viewModel: WordbookManageViewModel by viewModels {
        WordbookManageViewModel.factory((application as DanCiJiYiApp).container)
    }

    private lateinit var container: LinearLayout
    private lateinit var loading: ProgressBar
    private lateinit var error: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_wordbook_manage)

        container = findViewById(R.id.booksContainer)
        loading = findViewById(R.id.booksLoading)
        error = findViewById(R.id.booksError)
        findViewById<Button>(R.id.booksBack).setOnClickListener { finish() }
        findViewById<Button>(R.id.btnCreateBook).setOnClickListener { askCreate() }

        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                launch {
                    viewModel.state.collect {
                        when (it) {
                            WordbookManageUiState.Loading -> {
                                loading.visibility = View.VISIBLE
                                container.visibility = View.GONE
                                error.visibility = View.GONE
                            }

                            is WordbookManageUiState.Error -> {
                                loading.visibility = View.GONE
                                container.visibility = View.GONE
                                error.visibility = View.VISIBLE
                                error.text = "加载失败：${it.message}"
                            }

                            is WordbookManageUiState.Content -> {
                                loading.visibility = View.GONE
                                error.visibility = View.GONE
                                container.visibility = View.VISIBLE
                                render(it.books)
                            }
                        }
                    }
                }
                launch {
                    viewModel.message.collect { msg ->
                        if (msg != null) {
                            Toast.makeText(this@WordbookManageActivity, msg, Toast.LENGTH_SHORT).show()
                            viewModel.consumeMessage()
                        }
                    }
                }
            }
        }
    }

    private fun render(books: List<WordbookWithStats>) {
        container.removeAllViews()
        if (books.isEmpty()) {
            container.addView(TextView(this).apply {
                text = "还没有词库，点上面的「新建词库」创建"
                textSize = 14f
                setPadding(0, 24, 0, 0)
            })
            return
        }
        books.forEach { addBookCard(it) }
    }

    private fun addBookCard(item: WordbookWithStats) {
        val archived = item.wordbook.archivedAt != null
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundResource(R.drawable.bg_card)
            setPadding(32, 28, 32, 20)
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT,
            ).apply { bottomMargin = 20 }
        }

        card.addView(TextView(this).apply {
            text = item.wordbook.name + if (archived) "（已归档）" else ""
            textSize = 17f
            setTextColor(if (archived) 0xFF9CA3AF.toInt() else 0xFF1F2937.toInt())
        })

        card.addView(TextView(this).apply {
            text = "共 ${item.wordCount} 词 · 今日到期 ${item.dueCount}"
            textSize = 12f
            setTextColor(0xFF6B7280.toInt())
            setPadding(0, 6, 0, 12)
        })

        // 操作按钮：归档后只允许「恢复 / 彻底删除」，未归档允许「切换 / 重命名 / 归档」
        val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        if (!archived) {
            row.addView(actionButton("切换") {
                startActivity(
                    Intent(this, WordListActivity::class.java)
                        .putExtra(WordListActivity.EXTRA_BOOK_ID, item.wordbook.id),
                )
            })
            row.addView(actionButton("重命名") { askRename(item) })
            row.addView(actionButton("归档") { viewModel.archive(item.wordbook.id) })
        } else {
            row.addView(actionButton("恢复") { viewModel.restore(item.wordbook.id) })
            row.addView(actionButton("彻底删除") { confirmPurge(item) })
        }
        card.addView(row)
        container.addView(card)
    }

    private fun actionButton(text: String, onClick: () -> Unit): Button =
        Button(this).apply {
            this.text = text
            textSize = 12f
            minHeight = 0
            setPadding(28, 12, 28, 12)
            setOnClickListener { onClick() }
        }

    private fun askCreate() {
        val input = EditText(this).apply {
            hint = "词库名"
            inputType = InputType.TYPE_CLASS_TEXT
        }
        android.app.AlertDialog.Builder(this)
            .setTitle("新建词库")
            .setView(input)
            .setPositiveButton("确定") { _, _ -> viewModel.create(input.text.toString()) }
            .setNegativeButton("取消", null)
            .show()
    }

    private fun askRename(item: WordbookWithStats) {
        val input = EditText(this).apply {
            setText(item.wordbook.name)
            inputType = InputType.TYPE_CLASS_TEXT
        }
        android.app.AlertDialog.Builder(this)
            .setTitle("重命名")
            .setView(input)
            .setPositiveButton("确定") { _, _ -> viewModel.rename(item.wordbook.id, input.text.toString()) }
            .setNegativeButton("取消", null)
            .show()
    }

    private fun confirmPurge(item: WordbookWithStats) {
        android.app.AlertDialog.Builder(this)
            .setTitle("彻底删除「${item.wordbook.name}」？")
            .setMessage("将删除该词库的 ${item.wordCount} 个单词、它们的记忆状态与复习历史，且不可恢复。\n已归档词库的统计会一并清除（归档保留统计，彻底删除不行）。")
            .setPositiveButton("删除") { _, _ -> viewModel.purge(item.wordbook.id) }
            .setNegativeButton("取消", null)
            .show()
    }
}
