package com.dancijiyi.domain.repository

import com.dancijiyi.domain.model.AnswerOutcome
import com.dancijiyi.domain.model.Quality
import com.dancijiyi.domain.model.QueueOpenResult
import com.dancijiyi.domain.model.ReviewQueue
import kotlinx.coroutines.flow.Flow
import java.time.Instant

/**
 * 复习队列引擎契约。
 *
 * 与 [WordRepository] 分开的原因：队列是「有状态的一次会话」，
 * 而词库是「无状态的数据访问」，混在一起会让 Repository 职责过载。
 */
interface ReviewQueueRepository {

    /**
     * 打开（或恢复）今日队列。
     *
     * - 当天已有进行中的会话 → 直接恢复，[QueueOpenResult.resumed] = true（重启不丢队列）；
     * - 否则按优先级建队：过期最久 → 遗忘最多 → 阶段最低 → id 最小，取前「每日上限」个；
     *   上限值来自 [com.dancijiyi.domain.model.AlgorithmConfig]，可在设置页调整。
     */
    suspend fun openQueue(now: Instant): QueueOpenResult

    /** 观察队列剩余项（UI 联动：作答后自动推送新队列，无需手动刷新） */
    fun observeQueue(sessionId: Long): Flow<ReviewQueue>

    /**
     * 作答当前词：结算记忆状态 + 写复习流水 + 出队，三步在同一事务内完成。
     */
    suspend fun answer(
        sessionId: Long,
        wordId: Long,
        quality: Quality,
        durationMs: Long,
        now: Instant,
    ): AnswerOutcome

    /** 跳过：不计入作答、不写流水，仅移出本次队列 */
    suspend fun skip(sessionId: Long, wordId: Long)

    /** 取会话统计（完成页用） */
    suspend fun sessionStats(sessionId: Long): SessionStats

    /**
     * 把**今天的会话**重新来一轮。
     *
     * 场景：一轮复习完后，算法已把每个词的 next_due 推到将来，当天就没有到期词了，
     * 用户再点「开始复习」只会看到空状态。此方法把今天的会话重新激活：
     * 队列项全部重置为待复习、作答计数清零，返回同一个 sessionId。
     *
     * @return sessionId <= 0 表示今天还没有会话（没复习过，无可重做）
     */
    suspend fun replayToday(now: Instant): QueueOpenResult
}

data class SessionStats(
    val plannedCount: Int,
    val answeredCount: Int,
    val skippedCount: Int,
    val deferredCount: Int,
    val correctCount: Int,
    val averageDurationMs: Long,
    /** 各反馈档位的作答次数，用于结算页分布条 */
    val qualityCounts: Map<Quality, Int> = emptyMap(),
) {
    /** 答对率（认识 + 熟练 占比） */
    val correctRate: Int
        get() = if (answeredCount == 0) 0 else correctCount * 100 / answeredCount
}
