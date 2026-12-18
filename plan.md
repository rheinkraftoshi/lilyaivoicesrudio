Lily Voice Studio — Implementation Planning Prompt

1. Project Objective

Design a standalone, modular Voice Studio that can operate independently while also being accessible to LilyAI through an MCP server.

The studio should provide a complete voice-production environment, including:

- Text-to-Speech (TTS)
- Speech-to-Text (STT)
- Voice model management
- Voice selection and configuration
- Audio recording
- Audio playback and preview
- Audio editing and processing
- Audio conversion and export
- Provider and engine management
- MCP integration for LilyAI

The objective is to create reusable voice infrastructure rather than a single-purpose TTS application.

2. Core Architecture

Plan the project around three independent components.

A. Voice Studio

The user-facing application.

Responsibilities:

- Studio interface
- Voice library
- Audio workspace
- Generation controls
- Recording interface
- Playback and preview
- Project and audio management

B. Voice Engine Service

The execution layer responsible for audio processing and generation.

Responsibilities:

- TTS inference
- STT inference
- Voice model loading
- Audio processing
- Audio conversion
- Background generation jobs
- Engine lifecycle management

C. Voice MCP Server

The integration layer for LilyAI.

Responsibilities:

- Expose voice studio capabilities as MCP tools.
- Submit generation requests.
- Retrieve generated audio.
- List available voice models.
- Manage audio-processing jobs.
- Retrieve generation status.
- Return accessible audio references.

LilyAI must interact with the studio through defined interfaces rather than directly accessing engine internals.

3. Proposed Technology Stack

Evaluate the following technologies and recommend alternatives when technically justified.

Frontend

- React
- TypeScript
- Vite

Backend and Routing

- Cloudflare Workers
- TypeScript
- REST API

Storage

- Cloudflare R2 for audio files and model artifacts where appropriate.
- Evaluate alternative free storage providers.
- Separate metadata storage from binary audio storage.

Voice Engines

Evaluate:

- Piper TTS
- Kokoro TTS
- Whisper STT

Audio Processing

- FFmpeg
- Web Audio API
- Evaluate waveform visualization and browser-based editing libraries.

Integration

- Model/provider adapters
- MCP SDK
- Job queue and status management

Do not assume every component can run inside Cloudflare Workers.

Identify which operations require a Linux execution environment.

4. Provider Architecture

Design a provider-independent architecture.

Requirements:

- Multiple TTS providers.
- Multiple STT providers.
- Replaceable voice engines.
- Independent provider configurations.
- Consistent input/output contracts.
- Provider health monitoring.
- Model availability checking.
- Error handling and fallback mechanisms.

Adding a new provider must not require rewriting the core application.

5. Functional Modules

Create an implementation plan for each module.

Module 1: Text-to-Speech

- Text input.
- Voice selection.
- Language selection.
- Speaking speed.
- Pitch and supported voice controls.
- Audio generation.
- Generation progress.
- Audio preview.
- Download and export.

Module 2: Speech-to-Text

- Audio upload.
- Microphone recording.
- Transcription.
- Language detection where supported.
- Timestamp support.
- Transcript export.

Module 3: Voice Library

- Voice model catalog.
- Voice metadata.
- Language information.
- Model compatibility.
- Model installation and removal.
- Voice previews.
- Model storage management.

Module 4: Audio Workspace

- Audio playback.
- Waveform visualization.
- Audio trimming.
- Audio merging.
- Volume adjustment.
- Audio conversion.
- Export management.

Module 5: Recording Studio

- Microphone selection.
- Recording controls.
- Recording preview.
- Recording import.
- Audio file management.

Module 6: MCP Integration

Design tools for LilyAI, including:

- generate_speech
- list_voices
- get_voice_details
- preview_audio
- transcribe_audio
- convert_audio
- get_generation_status
- list_audio_projects
- get_audio_file

Define the input schemas, output schemas, permissions, and expected behavior for each tool.

6. Deployment Architecture

Evaluate a hybrid deployment.

Proposed responsibilities:

Cloudflare Pages

- Host the frontend.

Cloudflare Workers

- API routing.
- Authentication.
- Request validation.
- Provider management.
- Job coordination.

Cloudflare R2

- Audio storage.
- Export storage.
- Model artifact storage when appropriate.

Linux Execution Environment

- Piper inference.
- Kokoro inference.
- Whisper inference.
- FFmpeg processing.
- Background tasks.

Investigate free-tier limitations and actual resource requirements.

Do not assume free-tier services provide permanent compute, unrestricted storage, or unlimited execution.

Avoid mandatory paid services and credit-card-dependent solutions where possible.

7. Security and Key Management

Plan:

- Secure provider credentials.
- Environment variable handling.
- API authentication.
- MCP authentication.
- Upload validation.
- File size restrictions.
- Access permissions.
- Storage access control.
- Secure audio delivery.
- Rate limiting.
- Protection against unauthorized model downloads.

Provider keys must never be exposed to the frontend.

8. Performance and Resource Management

Evaluate:

- CPU and RAM requirements.
- Model sizes.
- Model loading and unloading.
- Concurrent generation.
- Queue management.
- Temporary file cleanup.
- Audio streaming.
- Storage bandwidth.
- Cold-start behavior.

Prioritize lightweight engines and efficient resource utilization.

Clearly distinguish browser-based processing from server-side processing.

9. Documentation Requirements

Produce:

- Architecture overview.
- Component responsibility map.
- Repository structure.
- Module dependency map.
- API specifications.
- MCP tool specifications.
- Provider adapter specifications.
- Database and storage design.
- Deployment guide.
- Security design.
- Testing strategy.

Use diagrams where useful.

10. Implementation Roadmap

Divide implementation into independently testable phases.

Each phase must include:

1. Objective.
2. Required components.
3. Technical decisions.
4. Dependencies.
5. Files and directories expected.
6. Implementation tasks.
7. Testing requirements.
8. Acceptance criteria.
9. Resource requirements.
10. Known limitations.

Prioritize a working TTS pipeline before expanding into the complete studio.

11. Planning Restrictions

IMPORTANT:

- DO NOT create source files.
- DO NOT modify existing files.
- DO NOT install dependencies.
- DO NOT deploy anything.
- DO NOT generate placeholder implementations.
- DO NOT make architectural decisions without explaining their reasoning.
- DO NOT assume a provider is free without verifying its limitations.
- DO NOT introduce unnecessary frameworks.
- DO NOT combine unrelated responsibilities into one module.

Research first, plan second.

If a proposed technology is unsuitable, explain why and suggest a replacement.

If critical information is missing, identify it explicitly rather than inventing assumptions.

12. Final Deliverables

Produce the following planning documents:

1. "architecture.md"
2. "technology-evaluation.md"
3. "repository-structure.md"
4. "module-specifications.md"
5. "provider-architecture.md"
6. "api-specification.md"
7. "mcp-specification.md"
8. "storage-design.md"
9. "security-plan.md"
10. "deployment-plan.md"
11. "implementation-roadmap.md"
12. "resource-requirements.md"

All documents must agree with one another.

Final Instruction

Your responsibility is to act as the system architect and technical planner.

Deliver a technically realistic, modular, cost-conscious implementation plan for Lily Voice Studio.

Do not begin implementation until the complete planning documents have been reviewed and explicitly approved by the project owner.
