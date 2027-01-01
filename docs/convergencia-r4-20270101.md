# MOTRIZ R4 rebase candidate (01/01/2027)

Canonical base c61647d8bf997e3514e8cea5b601758f7da21d55; R4 source f7cc309071ac835b44b56063f9342a7b1ca3f08e. Overlay 62 paths: all 57 newly introduced R4 paths absent from current main; five R4 modified files had exact unchanged content from merge base 3df81438badb8a2bc86285798d468a8ec7a7adec. No paths removed and no replacement of current data/motor library. CI verifies Git blob identity for 61/62 R4 changes; the one changed file is the CI branch trigger with added preservation and existing main regressions. Two files added: this note and exact tree verifier.

Candidate only, MOTRIZ 0.5.1 base version remains unchanged and no release or install. Future release requires separately reviewed version and compatible native capabilities. R4 does not provide a production host-injected review grant by default; missing approval stays disabled. Idea-only individual grants remain required. Existing campaign authorization never confers review or idea scope. CI fixtures are synthetic and never use actual user contracts or local state.

Test native R2/R3/R4 source + frozen QA, entrypoint with disposable profiles, existing main unified catalogue and R24 source regressions, and exact tree preservation. Verify complete CI before considering any rollout. No actual user PC or database touched.
