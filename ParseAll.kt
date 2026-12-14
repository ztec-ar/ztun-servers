import com.ztun.data.model.*
import com.ztun.data.parse.*
import kotlinx.serialization.json.*
import java.io.File

private val GENERIC = setOf("ztun-ss", "ztun", "ss", "vless", "trojan", "vmess", "🔒", "lock")

fun readable(p: Profile): String {
    val proto = when (p.protocol) {
        ProtocolType.VLESS -> "VLESS"
        ProtocolType.VMESS -> "VMess"
        ProtocolType.TROJAN -> "Trojan"
        ProtocolType.SHADOWSOCKS -> "Shadowsocks"
    }
    val raw = p.name.trim()
    val clean = raw.replace(Regex("[\\p{So}\\p{Cn}]"), "").trim()
    val usable = clean.length >= 3 && clean.lowercase() !in GENERIC && !clean.startsWith("Ztun", ignoreCase = true)
    val tail = if (usable) clean.take(28) else p.server
    return "$proto - $tail"
}

fun main(args: Array<String>) {
    val lines = File(args[0]).readLines().map { it.trim() }.filter { it.isNotEmpty() }
    val ok = mutableListOf<Profile>()
    val bad = mutableListOf<Pair<String, String>>()
    for (l in lines) {
        when (val r = ShareLinkParser.parse(l)) {
            is ParseResult.Success -> ok.add(r.profile.copy(name = readable(r.profile)))
            is ParseResult.Failure -> bad.add(l to r.error.message)
        }
    }
    val arr = JsonArray(ok.map { ProfileJson.instance.encodeToJsonElement(it) })
    File(args[1]).writeText(arr.toString())
    println("parsed=${ok.size} failed=${bad.size} of ${lines.size}")
    for ((l, e) in bad) println("FAIL: $e <- ${l.take(60)}")
    val counts = ok.groupingBy { it.protocol }.eachCount()
    println("by protocol: $counts")
    val hosts = ok.map { it.server }.toSet()
    println("distinct hosts: ${hosts.size}")
    println("sample names: " + ok.take(5).map { it.name })
}
