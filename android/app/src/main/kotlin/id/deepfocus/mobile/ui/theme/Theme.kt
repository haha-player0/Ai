package id.deepfocus.mobile.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val DeepInk = Color(0xFF0B3A35)
val DeepGreen = Color(0xFF086650)
val MintAccent = Color(0xFFAEF5BF)
val SoftMint = Color(0xFFD9F2E4)
val FogBg = Color(0xFFF2F7F4)
val MutedTeal = Color(0xFF476863)
val WarnAmber = Color(0xFFB45309)
val AlertRed = Color(0xFFB91C1C)

private val DeepFocusColors = lightColorScheme(
    primary = DeepGreen,
    onPrimary = Color.White,
    primaryContainer = SoftMint,
    onPrimaryContainer = DeepInk,
    secondary = DeepInk,
    onSecondary = Color.White,
    secondaryContainer = Color(0xFFE1EEE6),
    onSecondaryContainer = DeepInk,
    background = FogBg,
    onBackground = DeepInk,
    surface = Color.White,
    onSurface = DeepInk,
    surfaceVariant = Color(0xFFE7F0EC),
    onSurfaceVariant = MutedTeal,
    outline = Color(0xFFB5CBC3)
)

@Composable
fun DeepFocusTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = DeepFocusColors,
        content = content
    )
}
