package com.dancijiyi.app.ui.wordbook

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import com.dancijiyi.app.di.AppContainer
import com.dancijiyi.domain.model.WordbookWithStats
import com.dancijiyi.domain.repository.WordRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import java.time.Clock
import java.time.Instant

/** 词库管理页状态 */
sealed interface WordbookManageUiState {
    data object Loading : WordbookManageUiState

    data class Error(val message: String) : WordbookManageUiState

    data class Content(val books: List<WordbookWithStats>) : WordbookManageUiState
}

/**
 * 词库管理 ViewModel。
 *
 * 负责「新建 / 重命名 / 归档 / 恢复 / 彻底删除」五个动作；
 * 列表数据来自 observeAllWordbooks（含已归档），写库后 Flow 自动刷新。
 */
class WordbookManageViewModel(
    private val repository: WordRepository,
    private val clock: Clock,
) : ViewModel() {

    private val _message = MutableStateFlow<String?>(null)
    val message: StateFlow<String?> = _message.asStateFlow()

    fun consumeMessage() {
        _message.value = null
    }

    val state: StateFlow<WordbookManageUiState> =
        repository.observeAllWordbooks(Instant.now(clock))
            .map<List<WordbookWithStats>, WordbookManageUiState> { books ->
                WordbookManageUiState.Content(books)
            }
            .catch { e -> emit(WordbookManageUiState.Error(e.message ?: "加载失败")) }
            .stateIn(
                scope = viewModelScope,
                started = SharingStarted.WhileSubscribed(5_000),
                initialValue = WordbookManageUiState.Loading,
            )

    fun create(name: String) {
        val trimmed = name.trim()
        if (trimmed.isEmpty()) { _message.value = "词库名不能为空"; return }
        act("已新建词库：$trimmed") { repository.createWordbook(trimmed) }
    }

    fun rename(id: Long, name: String) {
        val trimmed = name.trim()
        if (trimmed.isEmpty()) { _message.value = "词库名不能为空"; return }
        act("已重命名为：$trimmed") { repository.renameWordbook(id, trimmed) }
    }

    fun archive(id: Long) =
        act("已归档（数据保留，统计继续计入）") { repository.archiveWordbook(id, Instant.now(clock)) }

    fun restore(id: Long) = act("已恢复") { repository.restoreWordbook(id) }

    fun purge(id: Long) = act("已彻底删除") { repository.purgeWordbook(id) }

    private fun act(successMessage: String, block: suspend () -> Unit) {
        viewModelScope.launch {
            runCatching { block() }
                .onSuccess { _message.value = successMessage }
                .onFailure { _message.value = "操作失败：${it.message}" }
        }
    }

    companion object {
        fun factory(container: AppContainer): ViewModelProvider.Factory = viewModelFactory {
            initializer { WordbookManageViewModel(container.repository, container.clock) }
        }
    }
}
