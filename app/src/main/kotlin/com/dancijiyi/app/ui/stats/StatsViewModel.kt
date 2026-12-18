package com.dancijiyi.app.ui.stats

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import com.dancijiyi.app.di.AppContainer
import com.dancijiyi.domain.model.Statistics
import com.dancijiyi.domain.repository.WordRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import java.time.Clock
import java.time.DayOfWeek
import java.time.Instant
import java.time.LocalDate
import java.time.temporal.TemporalAdjusters

/** 统计页状态（全状态 UI：Loading / Content / Error） */
sealed interface StatsUiState {
    data object Loading : StatsUiState
    data class Content(
        val today: Statistics,
        val week: Statistics,
        val all: Statistics,
    ) : StatsUiState

    data class Error(val message: String) : StatsUiState
}

/**
 * 学习统计页 ViewModel。
 *
 * 数据来源：`WordRepository.statistics(since)` —— 一个方法查「某个时间点之后」的
 * 复习次数与答对次数；这里用三个时间点（今天 0 点 / 本周一 0 点 / 纪元起点）查三次，
 * 得到今日 / 本周 / 全部三组数据。
 *
 * 为什么不用 Flow：统计是**一次性快照**（进页面查一次即可），
 * 没必要为它挂一个常驻 Room Flow；页面每次进入会重新 load()。
 */
class StatsViewModel(
    private val repository: WordRepository,
    private val clock: Clock,
) : ViewModel() {

    private val _state = MutableStateFlow<StatsUiState>(StatsUiState.Loading)
    val state: StateFlow<StatsUiState> = _state.asStateFlow()

    init {
        load()
    }

    fun load() {
        _state.value = StatsUiState.Loading
        viewModelScope.launch {
            val result = runCatching {
                val todayStart = startOfToday()
                val weekStart = startOfThisWeek()
                StatsUiState.Content(
                    today = repository.statistics(todayStart),
                    week = repository.statistics(weekStart),
                    all = repository.statistics(Instant.EPOCH),
                )
            }
            _state.value = result.getOrElse { StatsUiState.Error(it.message ?: "加载失败") }
        }
    }

    /** 今天 0 点（按注入的时钟时区，便于测试） */
    private fun startOfToday(): Instant =
        LocalDate.now(clock).atStartOfDay(clock.zone).toInstant()

    /** 本周一 0 点 */
    private fun startOfThisWeek(): Instant =
        LocalDate.now(clock)
            .with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY))
            .atStartOfDay(clock.zone)
            .toInstant()

    companion object {
        fun factory(container: AppContainer): ViewModelProvider.Factory = viewModelFactory {
            initializer { StatsViewModel(container.repository, container.clock) }
        }
    }
}
