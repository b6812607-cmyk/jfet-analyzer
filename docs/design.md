# FET Bias Web App — Data Flow

Derived from `docs/superpowers/specs/2026-12-15-fet-bias-web-app-design.md`.

```mermaid
flowchart TD
    IN["Input<br/>I_DSS · V_P · R_S · R_D · V_DD<br/>(V, mA, kΩ)"]
    VAL["Validation"]
    TM["Transfer Model<br/>I_D = I_DSS (1 − V_GS / V_P)²"]
    SOLVE["Self-Bias Solver<br/>V_GS = −I_D·R_S → Q-point"]
    PLOT["Plot<br/>transfer characteristic + Q-point"]
    WARN["Warning<br/>invalid input · ohmic · V_DS < 0"]

    IN --> VAL
    VAL -- "valid" --> TM
    VAL -- "invalid" --> WARN
    TM --> SOLVE
    SOLVE --> PLOT
    SOLVE -- "not saturation" --> WARN
```

Invalid input stops before the plot. An ohmic or negative-`V_DS` Q-point is
still plotted, as a hollow red marker, together with the warning.
