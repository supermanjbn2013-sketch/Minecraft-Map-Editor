package com.jabin.minecraftmapeditor

import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Read-only Bedrock level.dat header and little-endian NBT metadata reader.
 * It intentionally never writes level.dat or changes world data.
 */
internal object LevelDatReader {
    data class Result(
        val formatVersion: Long,
        val declaredNbtBytes: Long,
        val rootName: String,
        val values: Map<String, String>
    )

    fun read(file: File): Result {
        require(file.isFile) { "level.dat is missing." }
        require(file.length() in 9L..(64L * 1024 * 1024)) { "level.dat size is outside the safe read limit." }
        val bytes = file.readBytes()
        val header = ByteBuffer.wrap(bytes, 0, 8).order(ByteOrder.LITTLE_ENDIAN)
        val version = header.int.toLong() and 0xffffffffL
        val declared = header.int.toLong() and 0xffffffffL
        require(version > 0) { "Unsupported level.dat header version." }
        require(declared <= bytes.size - 8L) { "level.dat NBT length exceeds the file size." }
        require(declared >= 1) { "level.dat contains no NBT payload." }

        val reader = NbtCursor(bytes, 8, 8 + declared.toInt())
        val rootType = reader.u8()
        require(rootType == 10) { "level.dat root tag is not a compound." }
        val rootName = reader.string()
        val values = linkedMapOf<String, String>()
        reader.compound("", values, 0)
        return Result(version, declared, rootName, values)
    }

    private class NbtCursor(
        private val data: ByteArray,
        start: Int,
        private val limit: Int
    ) {
        private var pos = start

        private fun need(count: Int) {
            require(count >= 0 && pos <= limit - count) { "Truncated or invalid NBT payload." }
        }
        fun u8(): Int { need(1); return data[pos++].toInt() and 0xff }
        private fun i16(): Int {
            need(2)
            val v = (data[pos].toInt() and 0xff) or ((data[pos + 1].toInt() and 0xff) shl 8)
            pos += 2
            return v
        }
        private fun i32(): Int {
            need(4)
            val v = (data[pos].toInt() and 0xff) or
                ((data[pos + 1].toInt() and 0xff) shl 8) or
                ((data[pos + 2].toInt() and 0xff) shl 16) or
                (data[pos + 3].toInt() shl 24)
            pos += 4
            return v
        }
        private fun i64(): Long {
            val low = i32().toLong() and 0xffffffffL
            val high = i32().toLong()
            return low or (high shl 32)
        }
        private fun f32() = java.lang.Float.intBitsToFloat(i32())
        private fun f64() = java.lang.Double.longBitsToDouble(i64())
        fun string(): String {
            val length = i16()
            need(length)
            val value = String(data, pos, length, Charsets.UTF_8)
            pos += length
            return value
        }
        private fun count(): Int {
            val n = i32()
            require(n in 0..4_000_000) { "NBT collection length is outside the safety limit." }
            return n
        }
        fun compound(prefix: String, out: MutableMap<String, String>, depth: Int) {
            require(depth <= 64) { "NBT nesting is too deep." }
            var tags = 0
            while (true) {
                val type = u8()
                if (type == 0) return
                require(type in 1..12) { "Unknown NBT tag type: $type" }
                val name = string()
                val path = if (prefix.isEmpty()) name else "$prefix.$name"
                readPayload(type, path, out, depth + 1)
                tags++
                require(tags <= 1_000_000) { "Too many NBT tags." }
            }
        }
        private fun readPayload(type: Int, path: String, out: MutableMap<String, String>, depth: Int) {
            require(depth <= 64) { "NBT nesting is too deep." }
            when (type) {
                1 -> out[path] = u8().toByte().toString()
                2 -> out[path] = i16().toString()
                3 -> out[path] = i32().toString()
                4 -> out[path] = i64().toString()
                5 -> out[path] = f32().toString()
                6 -> out[path] = f64().toString()
                7 -> { val n = count(); need(n); pos += n }
                8 -> out[path] = string()
                9 -> {
                    val childType = u8()
                    val n = count()
                    require(childType in 0..12) { "Invalid NBT list element type." }
                    repeat(n) { index ->
                        if (childType != 0) readPayload(childType, "$path[$index]", out, depth + 1)
                    }
                }
                10 -> compound(path, out, depth + 1)
                11 -> { val n = count(); need(Math.multiplyExact(n, 4)); pos += n * 4 }
                12 -> { val n = count(); need(Math.multiplyExact(n, 8)); pos += n * 8 }
            }
        }
    }
}
