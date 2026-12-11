// For a build without the Android SDK: gradle -c settings-protocol-only.gradle.kts :protocol:test
pluginManagement { repositories { mavenCentral(); gradlePluginPortal() } }
dependencyResolutionManagement { repositories { mavenCentral() } }
rootProject.name = "mote-remote"
include(":protocol")
