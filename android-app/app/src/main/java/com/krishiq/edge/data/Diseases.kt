package com.krishiq.edge.data

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

class Disease(val id: String, val name: String, val view: String, val summary: String, val cause: String?, val steps: List<String>, val sources: List<String>)

/** assets/diseases.json is exported from backend/app/core/disease_info.py, so web and phone show the same text. */
fun loadDiseases(context: Context): Map<String, Disease> {
    val all = JSONObject(context.assets.open("diseases.json").use { it.readBytes().decodeToString() })
    return all.keys().asSequence().associateWith { id ->
        val d = all.getJSONObject(id)
        Disease(id, d.getString("name"), d.getString("view"), d.getString("summary"),
            if (d.isNull("cause")) null else d.getString("cause"), d.getJSONArray("steps").strings(), d.getJSONArray("sources").strings())
    }
}

private fun JSONArray.strings() = List(length(), ::getString)
