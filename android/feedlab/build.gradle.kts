import java.io.File

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "id.deepfocus.feedlab"
    compileSdk = 35

    defaultConfig {
        applicationId = "id.deepfocus.feedlab"
        minSdk = 28
        targetSdk = 35
        versionCode = 13
        versionName = "0.13.0"
    }

    signingConfigs {
        create("release") {
            val keyPath = System.getenv("DF_KEY") ?: "${System.getProperty("user.home")}/.android/deepfocus-release.jks"
            val keyPass = System.getenv("DF_PASS") ?: ""
            val keyFile = File(keyPath)
            if (keyFile.isFile && keyPass.isNotEmpty()) {
                storeFile = keyFile
                storePassword = keyPass
                keyAlias = "deepfocus"
                keyPassword = keyPass
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            val rel = signingConfigs.getByName("release")
            signingConfig = if (rel.storeFile != null) rel else signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
}
