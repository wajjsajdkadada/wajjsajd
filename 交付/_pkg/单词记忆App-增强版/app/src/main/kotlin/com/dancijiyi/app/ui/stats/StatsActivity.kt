package com.dancijiyi.app.ui.stats

import android.os.Bundle
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import androidx.activity.viewModels
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import com.dancijiyi.app.DanCiJiYiApp
import com.dancijiyi.app.R
import com.dancijiyi.app.ui.BaseActivity
import kotlinx.coroutines.launch
import java.util.Locale

/**
 * 学习统计页。
 *
 * 只做「读」：数据全部来自 `statistics(since)`，不做任何写操作，
 * 所以页面出错时只需给「重试」按钮，不会污染数据。
 */
class StatsActivity : BaseActivity() {

    private val viewModel: StatsViewModel by viewModels {
        StatsViewModel.factory((application as DanCiJiYiApp).container)
    }

    private lateinit var loading: ProgressBar
    private lateinit var content: LinearLayout
    private lateinit var errorBox: LinearLayout
    private lateinit var errorText: TextView
    private lateinit var todayCount: TextView
    private lateinit var weekCount: TextView
    private lateinit var allCount: TextView
    private lateinit var correctRateAll: TextView
    private lateinit var correctRateDetail: TextView
    private lateinit var masteredText: TextView
    private lateinit var masteredProgress: ProgressBar

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_stats)

        loading = findViewById(R.id.statsLoading)
        content = findViewById(R.id.statsContent)
        errorBox = findViewById(R.id.statsErrorBox)
        errorText = findViewById(R.id.statsErrorText)
        todayCount = findViewById(R.id.todayCount)
        weekCount = findViewById(R.id.weekCount)
        allCount = findViewById(R.id.allCount)
        correctRateAll = findViewById(R.id.correctRateAll)
        correctRateDetail = findViewById(R.id.correctRateDetail)
        masteredText = findViewById(R.id.masteredText)
        masteredProgress = findViewById(R.id.masteredProgress)

        findViewById<Button>(R.id.statsRetry).setOnClickListener { viewModel.load() }

        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                viewModel.state.collect { render(it) }
            }
        }
    }

    private fun render(state: StatsUiState) {
        when (state) {
            StatsUiState.Loading -> {
                loading.visibility = View.VISIBLE
                content.visibility = View.GONE
                errorBox.visibility = View.GONE
            }

            is StatsUiState.Error -> {
                loading.visibility = View.GONE
                content.visibility = View.GONE
                errorBox.visibility = View.VISIBLE
                errorText.text = "统计加载失败：${state.message}"
            }

            is StatsUiState.Content -> {
                loading.visibility = View.GONE
                errorBox.visibility = View.GONE
                content.visibility = View.VISIBLE

                // 三个时间维度
                todayCount.text = state.today.totalReviews.toString()
                weekCount.text = state.week.totalReviews.toString()
                allCount.text = state.all.totalReviews.toString()

                // 正确率：大数字用「全部」，下面一行给今日/本周
                correctRateAll.text = percent(state.all.correctRate)
                correctRateDetail.text = "今日 ${percent(state.today.correctRate)} · 本周 ${percent(state.week.correctRate)}"

                // 掌握进度
                masteredText.text = "已掌握 ${state.all.masteredWords} / 跟踪 ${state.all.trackedWords} 词"
                masteredProgress.progress = if (state.all.trackedWords == 0) {
                    0
                } else {
                    (state.all.masteredWords * 100 / state.all.trackedWords).coerceIn(0, 100)
                }
            }
        }
    }

    /** 正确率格式化：0 → "0%"，0.8333 → "83%" */
    private fun percent(rate: Double): String =
        String.format(Locale.CHINA, "%.0f%%", rate * 100)
}
