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

// The small policy probe intentionally lives directly in src/kotlin so that
// the same file layout is also consumable by the repository's source scanner.
sourceSets {
    main {
        kotlin.srcDir(".")
    }
}

application { mainClass.set("dak.automerge.sam.ContractProbeKt") }
