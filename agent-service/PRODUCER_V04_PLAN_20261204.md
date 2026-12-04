# V0.4 implementation plan

STEP16 authorization: offline implementation only, no real keys/private stores/network requests.
Preserve V0.3 defaults and policy, original schemas and fixtures. Add explicit V0.4 runtime selection and prompt overlay. Reuse existing input/output/business validation and Mapper. Small extension hooks in Runtime/Adapter/Transport expose deadlines and telemetry. New module owns strict metadata-only trace, Host reuse and final-turn opportunity. All limits remain unchanged. No shared Backend/API contract changes.

Validation: new offline tests with Stub/Mock HTTP, affected existing regression, before/after same synthetic fixture policy, integrity and security manifest, new prepare scope, official Drive handover. No Git mutations.
