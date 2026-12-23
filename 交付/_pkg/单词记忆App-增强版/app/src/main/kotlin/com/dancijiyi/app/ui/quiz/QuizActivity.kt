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
    private lateinit var progressBar: ProgressBar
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
    private lateinit var modeCloze: Button
    private lateinit var quizExample: TextView
    private lateinit var quizExampleTranslation: TextView

    /** 4 个选项按钮（下标与 question.options 一一对应） */
    private lateinit var optionButtons: List<Button>

    /** 已经自动朗读过的题目下标：避免每次重组界面都重复发声 */
    private var lastAutoSpokenIndex = -1

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_quiz)

        progress = findViewById(R.id.quizProgress)
        progressBar = findViewById(R.id.quizProgressBar)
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
        modeCloze = findViewById(R.id.modeCloze)
        quizExample = findViewById(R.id.quizExample)
        quizExampleTranslation = findViewById(R.id.quizExampleTranslation)
        optionButtons = listOf(
            findViewById(R.id.option0),
            findViewById(R.id.option1),
            findViewById(R.id.option2),
            findViewById(R.id.option3),
        )

        modeChoice.setOnClickListener { viewModel.setMode(QuizMode.CHOICE) }
        modeSpelling.setOnClickListener { viewModel.setMode(QuizMode.SPELLING) }
        modeCloze.setOnClickListener { viewModel.setMode(QuizMode.CLOZE) }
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
                progressBar.progress = if (state.total == 0) 0 else state.index * 100 / state.total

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
                progressBar.progress = 100
                score.text = "答对 ${state.correctCount} / ${state.total} 题"
            }
        }
    }

    /** 模式按钮的选中态：主按钮实心 / 次按钮描边（三种模式统一处理） */
    private fun updateModeButtons(mode: QuizMode) {
        val modes = listOf(
            QuizMode.CHOICE to modeChoice,
            QuizMode.SPELLING to modeSpelling,
            QuizMode.CLOZE to modeCloze,
        )
        modes.forEach { (m, button) ->
            val selected = m == mode
            button.background = getDrawable(
                if (selected) R.drawable.bg_button_primary else R.drawable.bg_button_secondary,
            )
            button.setTextColor(if (selected) 0xFFFFFFFF.toInt() else 0xFF2E7D6E.toInt())
        }
    }

    /**
     * 题干按模式不同：
     * - 看词选义：显示单词 + 音标；
     * - 听音拼写：隐藏单词，显示中文释义提示，自动朗读；
     * - 例句填空：隐藏单词与音标、**也隐藏喇叭**（一读就剧透），显示挖空后的例句 + 翻译。
     */
    private fun renderQuestionHead(state: QuizUiState.InProgress) {
        when (state.mode) {
            QuizMode.CHOICE -> {
                speakButton.visibility = View.VISIBLE
                spelling.text = state.question.spelling
                spelling.visibility = View.VISIBLE
                phonetic.text = state.question.phonetic.orEmpty()
                phonetic.visibility = if (state.question.phonetic.isNullOrBlank()) View.GONE else View.VISIBLE
            }

            QuizMode.SPELLING -> {
                speakButton.visibility = View.VISIBLE
                spelling.text = ""
                spelling.visibility = View.GONE
                phonetic.text = state.question.meaning
                phonetic.visibility = View.VISIBLE
            }

            QuizMode.CLOZE -> {
                speakButton.visibility = View.GONE
                spelling.text = ""
                spelling.visibility = View.GONE
                phonetic.visibility = View.GONE
                quizExample.text = state.question.exampleBlank.orEmpty()
                quizExample.visibility = View.VISIBLE
                val translation = state.question.exampleTranslation
                quizExampleTranslation.text = translation.orEmpty()
                quizExampleTranslation.visibility =
                    if (translation.isNullOrBlank()) View.GONE else View.VISIBLE
            }
        }
        // 例句句子块只在填空模式显示
        if (state.mode != QuizMode.CLOZE) {
            quizExample.visibility = View.GONE
            quizExampleTranslation.visibility = View.GONE
        }
        spellingHint.visibility = if (state.mode == QuizMode.CHOICE) View.GONE else View.VISIBLE
        // 提示文案按模式区分（原来只有一个"听发音，拼出这个单词"，在填空模式里会误导）
        spellingHint.text = when (state.mode) {
            QuizMode.SPELLING -> "听发音，拼出这个单词"
            QuizMode.CLOZE -> "补全例句里空缺的单词（释义：${state.question.meaning}）"
            QuizMode.CHOICE -> ""
        }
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
        } else if (state.mode == QuizMode.SPELLING || state.mode == QuizMode.CLOZE) {
            "✗ 答错了\n正确答案：${state.question.spelling}\n释义：${state.question.meaning}"
        } else {
            "✗ 答错了\n正确答案：${state.question.meaning}"
        }

        nextButton.visibility = View.VISIBLE
        nextButton.text = if (state.index >= state.total - 1) "查看结果" else "下一题"
    }
}
