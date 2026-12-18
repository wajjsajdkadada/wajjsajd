package com.dancijiyi.app.ui.quiz

import android.os.Bundle
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.ImageButton
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import androidx.activity.viewModels
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import com.dancijiyi.app.DanCiJiYiApp
import com.dancijiyi.app.R
import com.dancijiyi.app.speech.WordSpeaker
import com.dancijiyi.app.ui.BaseActivity
import kotlinx.coroutines.launch

/**
 * 练习模式页面：看词选义（4 选 1）+ 听音拼写。
 *
 * 与复习页的区别：练习**不改**记忆调度（不写 review_state / review_log），
 * 只是"自测"，所以可以随便多刷几轮。
 */
class QuizActivity : BaseActivity() {

    private val viewModel: QuizViewModel by viewModels {
        QuizViewModel.factory((application as DanCiJiYiApp).container)
    }

    /** 朗读器：听音拼写模式需要；看词选义也可点喇叭 */
    private val speaker by lazy { WordSpeaker(this) }

    private lateinit var progress: TextView
    private lateinit var loading: ProgressBar
    private lateinit var body: LinearLayout
    private lateinit var finishedBox: LinearLayout
    private lateinit var spelling: TextView
    private lateinit var phonetic: TextView
    private lateinit var speakButton: ImageButton
    private lateinit var choiceBox: LinearLayout
    private lateinit var spellingBox: LinearLayout
    private lateinit var spellingHint: TextView
    private lateinit var spellingInput: EditText
    private lateinit var submitButton: Button
    private lateinit var feedback: TextView
    private lateinit var nextButton: Button
    private lateinit var score: TextView
    private lateinit var modeChoice: Button
    private lateinit var modeSpelling: Button

    /** 4 个选项按钮（下标与 question.options 一一对应） */
    private lateinit var optionButtons: List<Button>

    /** 已经自动朗读过的题目下标：避免每次重组界面都重复发声 */
    private var lastAutoSpokenIndex = -1

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_quiz)

        progress = findViewById(R.id.quizProgress)
        loading = findViewById(R.id.quizLoading)
        body = findViewById(R.id.quizBody)
        finishedBox = findViewById(R.id.quizFinishedBox)
        spelling = findViewById(R.id.quizSpelling)
        phonetic = findViewById(R.id.quizPhonetic)
        speakButton = findViewById(R.id.quizSpeak)
        choiceBox = findViewById(R.id.choiceBox)
        spellingBox = findViewById(R.id.spellingBox)
        spellingHint = findViewById(R.id.spellingHint)
        spellingInput = findViewById(R.id.spellingInput)
        submitButton = findViewById(R.id.btnSubmitSpelling)
        feedback = findViewById(R.id.quizFeedback)
        nextButton = findViewById(R.id.btnNext)
        score = findViewById(R.id.quizScore)
        modeChoice = findViewById(R.id.modeChoice)
        modeSpelling = findViewById(R.id.modeSpelling)
        optionButtons = listOf(
            findViewById(R.id.option0),
            findViewById(R.id.option1),
            findViewById(R.id.option2),
            findViewById(R.id.option3),
        )

        modeChoice.setOnClickListener { viewModel.setMode(QuizMode.CHOICE) }
        modeSpelling.setOnClickListener { viewModel.setMode(QuizMode.SPELLING) }
        optionButtons.forEachIndexed { index, button ->
            button.setOnClickListener { viewModel.choose(index) }
        }
        submitButton.setOnClickListener { viewModel.submitSpelling(spellingInput.text.toString()) }
        nextButton.setOnClickListener { viewModel.next() }
        speakButton.setOnClickListener {
            (viewModel.state.value as? QuizUiState.InProgress)?.question?.spelling?.let { speaker.speak(it) }
        }
        findViewById<Button>(R.id.quizAgain).setOnClickListener { viewModel.load() }
        findViewById<Button>(R.id.quizFinishBack).setOnClickListener { finish() }
        findViewById<Button>(R.id.quizBack).setOnClickListener { finish() }

        speaker.initialize()

        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                viewModel.state.collect { render(it) }
            }
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        speaker.shutdown()
    }

    private fun render(state: QuizUiState) {
        when (state) {
            QuizUiState.Loading -> {
                loading.visibility = View.VISIBLE
                body.visibility = View.GONE
                finishedBox.visibility = View.GONE
            }

            is QuizUiState.Error -> {
                loading.visibility = View.GONE
                finishedBox.visibility = View.GONE
                body.visibility = View.VISIBLE
                choiceBox.visibility = View.GONE
                spellingBox.visibility = View.GONE
                spelling.visibility = View.GONE
                phonetic.visibility = View.GONE
                speakButton.visibility = View.GONE
                nextButton.visibility = View.GONE
                feedback.visibility = View.VISIBLE
                feedback.setTextColor(0xFFD9534F.toInt())
                feedback.text = "无法开始练习：\n${state.message}"
                progress.text = ""
            }

            is QuizUiState.InProgress -> {
                loading.visibility = View.GONE
                finishedBox.visibility = View.GONE
                body.visibility = View.VISIBLE
                progress.text = "第 ${state.index + 1} / ${state.total} 题"

                updateModeButtons(state.mode)
                renderOptions(state)
                renderQuestionHead(state)

                // 拼写模式：每道新题自动读一遍（只读一次）
                if (state.mode == QuizMode.SPELLING && lastAutoSpokenIndex != state.index) {
                    lastAutoSpokenIndex = state.index
                    speaker.speak(state.question.spelling)
                }

                renderFeedback(state)
            }

            is QuizUiState.Finished -> {
                loading.visibility = View.GONE
                body.visibility = View.GONE
                finishedBox.visibility = View.VISIBLE
                progress.text = "已完成"
                score.text = "答对 ${state.correctCount} / ${state.total} 题"
            }
        }
    }

    /** 模式按钮的选中态：主按钮实心 / 次按钮描边 */
    private fun updateModeButtons(mode: QuizMode) {
        val isChoice = mode == QuizMode.CHOICE
        modeChoice.background = getDrawable(if (isChoice) R.drawable.bg_button_primary else R.drawable.bg_button_secondary)
        modeSpelling.background = getDrawable(if (isChoice) R.drawable.bg_button_secondary else R.drawable.bg_button_primary)
        modeChoice.setTextColor(if (isChoice) 0xFFFFFFFF.toInt() else 0xFF2E7D6E.toInt())
        modeSpelling.setTextColor(if (isChoice) 0xFF2E7D6E.toInt() else 0xFFFFFFFF.toInt())
    }

    /** 题干：选义模式显示拼写；拼写模式**隐藏拼写**（否则直接看答案了） */
    private fun renderQuestionHead(state: QuizUiState.InProgress) {
        speakButton.visibility = View.VISIBLE
        if (state.mode == QuizMode.CHOICE) {
            spelling.text = state.question.spelling
            spelling.visibility = View.VISIBLE
            phonetic.text = state.question.phonetic.orEmpty()
            phonetic.visibility = if (state.question.phonetic.isNullOrBlank()) View.GONE else View.VISIBLE
        } else {
            spelling.text = ""
            spelling.visibility = View.GONE
            phonetic.text = state.question.meaning // 拼写模式给中文释义当提示
            phonetic.visibility = View.VISIBLE
        }
        spellingHint.visibility = if (state.mode == QuizMode.SPELLING) View.VISIBLE else View.GONE
    }

    /** 选择题选项：答完后正确项标绿、错选项标红，并禁用全部按钮 */
    private fun renderOptions(state: QuizUiState.InProgress) {
        val isChoice = state.mode == QuizMode.CHOICE
        choiceBox.visibility = if (isChoice) View.VISIBLE else View.GONE
        spellingBox.visibility = if (isChoice) View.GONE else View.VISIBLE
        submitButton.isEnabled = !state.answered
        spellingInput.isEnabled = !state.answered

        if (!isChoice) return

        optionButtons.forEachIndexed { index, button ->
            val text = state.question.options.getOrNull(index).orEmpty()
            button.text = text
            button.isEnabled = !state.answered
            val isCorrectOption = text == state.question.meaning
            val isChosen = state.chosenIndex == index
            when {
                state.answered && isCorrectOption -> {
                    button.background = getDrawable(R.drawable.bg_button_recalled)
                    button.setTextColor(0xFFFFFFFF.toInt())
                }

                state.answered && isChosen -> {
                    button.background = getDrawable(R.drawable.bg_button_forgot)
                    button.setTextColor(0xFFFFFFFF.toInt())
                }

                else -> {
                    button.background = getDrawable(R.drawable.bg_button_secondary)
                    button.setTextColor(0xFF2E7D6E.toInt())
                }
            }
        }
    }

    private fun renderFeedback(state: QuizUiState.InProgress) {
        if (!state.answered) {
            feedback.visibility = View.GONE
            nextButton.visibility = View.GONE
            spellingInput.setText("")
            return
        }

        val correct = state.correct == true
        feedback.visibility = View.VISIBLE
        feedback.setTextColor(if (correct) 0xFF2E9E5B.toInt() else 0xFFD9534F.toInt())
        feedback.text = if (correct) {
            "✓ 答对了：${state.question.spelling}"
        } else if (state.mode == QuizMode.SPELLING) {
            "✗ 拼错了\n正确答案：${state.question.spelling}\n释义：${state.question.meaning}"
        } else {
            "✗ 答错了\n正确答案：${state.question.meaning}"
        }

        nextButton.visibility = View.VISIBLE
        nextButton.text = if (state.index >= state.total - 1) "查看结果" else "下一题"
    }
}
