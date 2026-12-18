package com.dancijiyi.app.ui.quiz

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import com.dancijiyi.app.di.AppContainer
import com.dancijiyi.domain.repository.WordRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch
import java.time.Clock
import java.time.Instant

/** 练习模式：看词选义 / 听音拼写 / 例句填空 */
enum class QuizMode {
    CHOICE,
    SPELLING,
    CLOZE,
}

/** 一道题（三种模式共用同一份题干） */
data class QuizQuestion(
    val spelling: String,
    val phonetic: String?,
    val meaning: String,
    /** 选择题的 4 个选项（已打乱，含正确答案的一条） */
    val options: List<String>,
    /** 例句（已被挖空目标词）——只有例句填空模式有值 */
    val exampleBlank: String? = null,
    /** 例句中文翻译 */
    val exampleTranslation: String? = null,
)

/** 练习页状态 */
sealed interface QuizUiState {
    data object Loading : QuizUiState
    data class Error(val message: String) : QuizUiState

    /** 作答中 */
    data class InProgress(
        val mode: QuizMode,
        val index: Int,
        val total: Int,
        val question: QuizQuestion,
        /** 是否已作答（未作答时反馈区隐藏） */
        val answered: Boolean,
        /** 是否答对（未作答时为 null） */
        val correct: Boolean?,
        /** 选择题选中的选项下标（拼写模式为 null） */
        val chosenIndex: Int?,
        val correctCount: Int,
    ) : QuizUiState

    /** 本轮结束 */
    data class Finished(val total: Int, val correctCount: Int) : QuizUiState
}

/**
 * 练习模式 ViewModel。
 *
 * 与「复习」的区别（很重要，答辩也这么讲）：
 * - 复习走艾宾浩斯调度，答题会**改写 next_due_at**，影响记忆曲线；
 * - 练习是**纯自测**：只判对错、不改调度状态，想练几遍都行。
 *
 * 题库来源：当前词库随机抽 20 个带释义的词；选择题的干扰项从同一批词里随机取 3 个。
 * 所以不需要新增数据表，也不需要联网。
 */
class QuizViewModel(
    private val repository: WordRepository,
    private val clock: Clock,
) : ViewModel() {

    private val _state = MutableStateFlow<QuizUiState>(QuizUiState.Loading)
    val state: StateFlow<QuizUiState> = _state.asStateFlow()

    private var questions: List<QuizQuestion> = emptyList()
    private var mode: QuizMode = QuizMode.CHOICE
    private var index: Int = 0
    private var correctCount: Int = 0
    private var answered: Boolean = false
    private var correctFlag: Boolean? = null
    private var chosenIndex: Int? = null

    init {
        load()
    }

    /** 抽题并重置进度（首次进入 / 点「再来一轮」） */
    fun load() {
        _state.value = QuizUiState.Loading
        viewModelScope.launch {
            runCatching {
                val now = Instant.now(clock)
                val bookId = repository.observeWordbooks(now).first().firstOrNull()?.wordbook?.id
                    ?: error("还没有词库，请先导入 CSV 或手动添加单词")
                val words = repository.observeWords(bookId).first()
                    .filter { it.word.meaning.isNotBlank() }
                if (words.size < 4) error("词库里的词太少（至少需要 4 个带释义的词）")

                // 例句填空只用带 example 的词；没有就明确报错（而不是出空白题）
                val pool = if (mode == QuizMode.CLOZE) {
                    words.filter { !it.word.example.isNullOrBlank() }
                        .ifEmpty { error("没有带例句的单词，无法开始例句填空（可导入含 example 列的 CSV）") }
                } else {
                    words
                }

                val picked = pool.shuffled().take(QUIZ_SIZE)
                val meaningPool = words.map { it.word.meaning }.distinct()

                questions = picked.map { item ->
                    val correct = item.word.meaning
                    // 干扰项：从其它词的中文释义里随机取 3 个，去重后打乱
                    val distractors = meaningPool
                        .filter { it != correct }
                        .shuffled()
                        .take(OPTION_COUNT - 1)
                    // 例句填空：把例句里的目标词替换成下划线（忽略大小写匹配）
                    val blank = if (mode == QuizMode.CLOZE) {
                        val ex = item.word.example.orEmpty()
                        val regex = Regex(Regex.escape(item.word.spelling), RegexOption.IGNORE_CASE)
                        if (regex.containsMatchIn(ex)) regex.replace(ex, "______") else ex
                    } else null
                    QuizQuestion(
                        spelling = item.word.spelling,
                        phonetic = item.word.phonetic,
                        meaning = correct,
                        options = (listOf(correct) + distractors).shuffled(),
                        exampleBlank = blank,
                        exampleTranslation = item.word.exampleTranslation,
                    )
                }
            }.onSuccess {
                resetProgress()
                emit()
            }.onFailure {
                _state.value = QuizUiState.Error(it.message ?: "题库加载失败")
            }
        }
    }

    fun setMode(newMode: QuizMode) {
        mode = newMode
        resetProgress()
        // 换模式要重新抽题：例句填空的题库（带例句的词）与前两种不同
        load()
    }

    /** 选择题：选中第 [optionIndex] 个选项 */
    fun choose(optionIndex: Int) {
        val current = _state.value as? QuizUiState.InProgress ?: return
        if (current.answered) return
        val isCorrect = current.question.options[optionIndex] == current.question.meaning
        chosenIndex = optionIndex
        recordAnswer(isCorrect)
        emit()
    }

    /** 拼写题：提交用户输入的字符串（忽略大小写与首尾空格） */
    fun submitSpelling(input: String) {
        val current = _state.value as? QuizUiState.InProgress ?: return
        if (current.answered) return
        val isCorrect = input.trim().equals(current.question.spelling, ignoreCase = true)
        recordAnswer(isCorrect)
        emit()
    }

    /** 下一题；已是最后一题则进入结算 */
    fun next() {
        if (!answered) return
        if (index >= questions.lastIndex) {
            _state.value = QuizUiState.Finished(total = questions.size, correctCount = correctCount)
            return
        }
        index++
        answered = false
        correctFlag = null
        chosenIndex = null
        emit()
    }

    private fun recordAnswer(isCorrect: Boolean) {
        answered = true
        correctFlag = isCorrect
        if (isCorrect) correctCount++
    }

    private fun resetProgress() {
        index = 0
        correctCount = 0
        answered = false
        correctFlag = null
        chosenIndex = null
    }

    private fun emit() {
        val question = questions.getOrNull(index) ?: return
        _state.value = QuizUiState.InProgress(
            mode = mode,
            index = index,
            total = questions.size,
            question = question,
            answered = answered,
            correct = correctFlag,
            chosenIndex = chosenIndex,
            correctCount = correctCount,
        )
    }

    companion object {
        /** 每轮抽题数 */
        private const val QUIZ_SIZE = 20

        /** 选择题选项数 */
        private const val OPTION_COUNT = 4

        fun factory(container: AppContainer): ViewModelProvider.Factory = viewModelFactory {
            initializer { QuizViewModel(container.repository, container.clock) }
        }
    }
}
