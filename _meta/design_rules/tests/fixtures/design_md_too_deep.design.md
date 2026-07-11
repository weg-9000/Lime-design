---
title: Too Deep
colors:
  primary: "#BA3D04"
typography:
  fontFamily:
    heading: "Inter"
---

# Too Deep

## Overview

`typography.fontFamily.*` is nested two levels below the top — beyond what
the fallback parser (no PyYAML) supports. Used to test the fallback's BLOCK
finding; `colors` (one level) must still parse fine.
