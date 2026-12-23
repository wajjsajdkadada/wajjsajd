package com.dancijiyi.app.ui

import android.os.Bundle
import android.view.View
import androidx.activity.ComponentActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.updatePadding

/**
 * 所有页面的基类：统一处理「状态栏内边距」。
 *
 * 为什么需要：本项目 targetSdk = 37，而 **Android 15（API 35）起强制启用 edge-to-edge**，
 * 内容会画到状态栏下面。实测截图里「单词列表」的标题与右上角按钮被状态栏压住，
 * 导致按钮点不到、标题被遮挡。
 *
 * 处理方式：不改 Window 的 decorFitsSystemWindows（那条路在 Android 15 已被弱化），
 * 而是在内容视图上加 `statusBars` 的 top padding，把整页内容整体下移；
 * 保留 edge-to-edge 的好处（页面切换动画、底部手势导航体验都不受影响）。
 *
 * 放在 `onContentChanged()` 里做：这个回调恰好是 `setContentView()` 之后触发，
 * 所以每个子类**不需要改任何代码**，只继承本类即可生效。
 */
open class BaseActivity : ComponentActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // 说明：真正的内边距处理在 onContentChanged() 里（那时 content 视图才存在）
    }

    override fun onContentChanged() {
        super.onContentChanged()
        val content = findViewById<View>(android.R.id.content) ?: return
        // 记录原始 padding：有些页面（如详情页 ScrollView 内部）自带边距，
        // 不能直接覆盖，要在此基础上叠加状态栏高度
        val baseTop = content.paddingTop
        ViewCompat.setOnApplyWindowInsetsListener(content) { view, insets ->
            val statusBarTop = insets.getInsets(WindowInsetsCompat.Type.statusBars()).top
            view.updatePadding(top = baseTop + statusBarTop)
            insets
        }
        ViewCompat.requestApplyInsets(content)
    }
}
