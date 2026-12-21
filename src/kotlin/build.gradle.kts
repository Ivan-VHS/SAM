plugins {
    kotlin("jvm") version "2.0.21"
    application
}

repositories { mavenCentral() }

kotlin {
    jvmToolchain(17)
    sourceSets {
        main {
            kotlin.srcDir(".")
        }
    }
}

application { mainClass.set("dak.automerge.sam.ContractProbeKt") }
