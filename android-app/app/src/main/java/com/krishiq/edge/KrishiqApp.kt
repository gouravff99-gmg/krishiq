package com.krishiq.edge

import android.app.Application
import com.krishiq.edge.data.History
import com.krishiq.edge.inference.Classifier

class KrishiqApp : Application() {
    val history by lazy { History(this) }
    private var loaded: Classifier? = null

    /** One model per process: on Android 9 to 11, Back ends the activity but not the process, and a second copy costs over 100 MB. */
    @Synchronized fun classifier(): Classifier =
        loaded ?: Classifier.load { name -> assets.open(name).use { it.readBytes() } }.also { loaded = it }
}
