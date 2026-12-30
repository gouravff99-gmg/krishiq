package com.krishiq.edge.data

import android.content.ContentResolver
import android.graphics.Bitmap
import android.graphics.ImageDecoder
import android.net.Uri
import com.krishiq.edge.inference.Pixels
import kotlin.math.max

/**
 * Opens a photo upright (EXIF applied) and small enough for a budget phone's memory. Throws IOException when unreadable.
 * Halves until the long side is [side]..2*[side]-1; the default is well above the 512 px quality check and 256 px model input.
 */
fun openPhoto(resolver: ContentResolver, uri: Uri, side: Int = 1024): Bitmap =
    ImageDecoder.decodeBitmap(ImageDecoder.createSource(resolver, uri)) { decoder, info, _ ->
        decoder.allocator = ImageDecoder.ALLOCATOR_SOFTWARE // pixels must be readable
        var sample = 1
        while (max(info.size.width, info.size.height) / (sample * 2) >= side) sample *= 2
        decoder.setTargetSampleSize(sample)
    }

fun Bitmap.toPixels(): Pixels {
    val px = IntArray(width * height)
    getPixels(px, 0, width, 0, 0, width, height)
    return Pixels(px, width, height)
}
