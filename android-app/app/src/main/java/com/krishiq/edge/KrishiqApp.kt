package com.krishiq.edge

import android.app.Application
import com.krishiq.edge.data.History

class KrishiqApp : Application() {
    val history by lazy { History(this) }
}
