# livekit-plugins-meshlite

Add a talking avatar to your voice AI agent. This LiveKit avatar plugin gives a
[LiveKit Agents](https://docs.livekit.io/agents/) voice agent a real-time AI avatar from
[MeshLite](https://meshlite.io), with lips that follow the agent's voice. Your agent keeps
its own speech-to-text, LLM and voice (or realtime model). The face is drawn on the
visitor's own phone or computer.

Toda Labs, the company that makes MeshLite, maintains this plugin. Step-by-step guide:
[meshlite.io/docs#livekit](https://meshlite.io/docs#livekit).

```
your agent (Python)  --POST /api/v1/client-sessions (secret key)-->  MeshLite
                     --meshlite.session_token RPC (visitor only)-->  visitor page (livekit-client)
                     --lk.audio_stream-->                            visitor page  -->  MeshLite avatar (face + lips)
                     <--playback RPCs----
```

- The agent starts the avatar: `meshlite.AvatarSession(api_key=...)` creates the MeshLite
  session with your secret key and hands its short, single-use token to the visitor page.
  Your web server only issues the LiveKit participant token.

- No video server, no GPU, no extra participant in the room: the agent sends its voice to
  the visitor page over the LiveKit data channel, using the LiveKit Agents avatar
  data-stream protocol, and the MeshLite web SDK animates the avatar locally.
- Interruptions work as usual: the face stops at once and reports the position really
  heard, so the chat context keeps only what the visitor heard.
- No MeshLite voice minutes are used. The session still counts as a conversation
  (concurrent conversations, seats, statistics) and lasts at most 2 hours.

## Install

```bash
pip install livekit-plugins-meshlite
```

Requires Python 3.10+ and `livekit-agents` 1.7 or later.

## Upgrading from 0.2.0

0.2.0 keeps working: there your web server creates the MeshLite session. To stay on it, pin
`livekit-plugins-meshlite==0.2.0` and follow the [0.2.0 README](https://github.com/meshlite-avatar/livekit-plugins-meshlite/tree/v0.2.0#readme).
To move to 0.3.0, make three changes:

1. Agent: pass `api_key`, `publishable_key`, `origin` and `avatar_id` to `meshlite.AvatarSession`
   (or set the `MESHLITE_*` environment variables below).
2. Server: stop creating the MeshLite session; only issue the LiveKit participant token.
3. Page: pass `sessionToken: () => sessionTokenFromAgent(room)` instead of a token from your
   server (see [Browser side](#browser-side)).

## Agent side

```python
from livekit.agents import Agent, AgentSession, JobContext
from livekit.plugins import meshlite

async def entrypoint(ctx: JobContext):
    await ctx.connect()
    session = AgentSession(stt=..., llm=..., tts=...)   # or a realtime model

    avatar = meshlite.AvatarSession(
        api_key=os.environ["MESHLITE_API_KEY"],               # secret key ml_sk_..., stays in the agent
        publishable_key=os.environ["MESHLITE_PUBLISHABLE_KEY"],
        origin="https://www.example.com",                     # the website that shows the face
        avatar_id="your-avatar-id",
    )
    await avatar.start(session, room=ctx.room)  # after ctx.connect(), before session.start()

    await session.start(agent=Agent(instructions="..."), room=ctx.room)
```

Each argument can also come from the environment: `MESHLITE_API_KEY`,
`MESHLITE_PUBLISHABLE_KEY`, `MESHLITE_ORIGIN`, `MESHLITE_AVATAR_ID` (and `MESHLITE_API_URL`).

`AvatarSession.start()` waits for the visitor participant (the first standard participant,
or `visitor_identity`), offers the MeshLite session to that participant with the RPC
`meshlite.session_token`, and installs LiveKit's `DataStreamAudioOutput` as the session
audio output. The agent then publishes no audio track: its voice reaches the page as data
and the MeshLite SDK plays it in sync with the face.

| Argument | Default | Meaning |
|---|---|---|
| `api_key` | `MESHLITE_API_KEY` | MeshLite secret key (`ml_sk_...`), never sent into the room |
| `publishable_key` | `MESHLITE_PUBLISHABLE_KEY` | publishable key of the same workspace and environment |
| `origin` | `MESHLITE_ORIGIN` | exact website origin, declared in the MeshLite console (`https://`, or `http://localhost` with test keys) |
| `avatar_id` | `MESHLITE_AVATAR_ID` | avatar to show; the workspace default when empty |
| `language` | none | start language of the lips: `"en"`, `"fr"` or `"zh-CN"` |
| `max_session_tokens` | `10` | sessions the agent hands out per conversation (page reloads, retries) |
| `visitor_identity` | first standard participant | browser participant whose page shows the avatar |
| `sample_rate` | `24000` | PCM rate sent to the page (8000 to 48000) |
| `clear_buffer_timeout` | `2.0` | seconds to wait for the page to confirm an interruption |
| `follow_language` | `True` | send the language of each agent reply to the page (see below) |

### How the session reaches the page, safely

- The secret key stays in the agent process, on your servers, exactly where your backend
  kept it before. Only the short session token (single use, 120 seconds) enters the room.
- The origin comes from the agent configuration, never from the room. MeshLite still checks,
  when the page exchanges the token, that the browser's real `Origin` is that origin, that it
  is still allowed, and that the publishable key matches.
- The token goes only to the visitor participant, by a point-to-point RPC whose caller
  identity is set by the LiveKit server; anyone else gets error `2001`. It is never a
  participant attribute or a broadcast message.
- The page cannot choose the origin, the avatar or the audio mode: the agent ignores the RPC
  payload. One request at a time, at least one second apart (`2002`), and at most
  `max_session_tokens` per conversation (`2003`).
- A refusal from MeshLite comes back as error `2001` with `{"code", "retryable"}` in the
  error data; neither keys nor tokens are logged.

### Language of the lips

MeshLite computes the lips with one small speech model per language (English, French,
Mandarin Chinese). Since 0.2.0, at the end of each agent reply `AvatarSession` recognises
the language of the reply text and, when it changed, tells the page with the RPC
`meshlite.set_language` (`{"language": "en" | "fr" | "zh-CN"}`). The page (MeshLite web
SDK 1.11.62 or later) switches the lip model from the next reply on. Short or ambiguous
replies, and other languages, change nothing; an older page answers "unsupported method",
which is logged and retried at the next reply.

```python
avatar = meshlite.AvatarSession(follow_language=False)   # keep the session language
await avatar.set_language("en")                          # or force one: "en", "fr", "zh-CN"
avatar.language                                          # last language the page accepted
```

`meshlite.spoken_language_of(text)` exposes the detection rule (the same as the MeshLite
managed voice): Chinese when at least 4 ideographs make more than 30 % of the letters,
otherwise French or English when at least 4 common words lean two to one, else `None`.

### Audio format

One `lk.audio_stream` byte stream per speech segment: raw 16-bit signed little-endian PCM
(usually mono), 24 kHz by default, with `sample_rate` and `num_channels` stream attributes. The
agent sends the `lk.clear_buffer` RPC on interruption; the page answers with the
`lk.playback_started` and `lk.playback_finished` RPCs
(`{"playback_position": float, "interrupted": bool}`).

The data-stream protocol cannot pause and resume a segment. If your agent version offers
false-interruption resume, disable it: `AgentSession(..., resume_false_interruption=False)`.

## Browser side

You need a MeshLite account on a plan that can embed the SDK on a website, a declared
domain, a publishable key and a secret key of the same environment, and an avatar id
(all in the MeshLite console).

Your server only creates the LiveKit participant token.

**1. Ask the agent for the MeshLite session.** The SDK calls `sessionToken` whenever it
needs a session, so pass a function:

```js
async function sessionTokenFromAgent(room) {
  for (let attempt = 0; attempt < 30; attempt++) {
    const agent = [...room.remoteParticipants.values()].find((p) => p.isAgent);
    if (agent) {
      try {
        const reply = await room.localParticipant.performRpc({
          destinationIdentity: agent.identity, method: "meshlite.session_token", payload: "{}",
        });
        return JSON.parse(reply).sessionToken;
      } catch (error) {
        if (![1400, 1401, 2002].includes(error.code)) throw error;   // agent not ready yet, or busy
      }
    }
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  throw new Error("The agent did not hand over the MeshLite session.");
}
```

**2. The visitor page mounts the avatar and attaches the room** before connecting:

```html
<div id="avatar" style="width:340px;height:510px"></div>
<script src="https://console.meshlite.io/sdk/1.11.52/meshlite.js" crossorigin="anonymous"></script>
<script type="module">
  import { Room } from "https://cdn.jsdelivr.net/npm/livekit-client@2.23.0/+esm";

  const room = new Room();
  const avatar = MeshLite.mount({
    container: "#avatar",
    avatar: "your-avatar-id",
    publishableKey: "ml_pk_live_...",
    sessionToken: () => sessionTokenFromAgent(room),   // from the agent (step 1)
    audio: "livekit",
  });

  const link = avatar.attachLiveKit(room);         // attach before connect so no speech is missed
  link.on("ready", ({ output }) => console.log("avatar ready, voice played by", output));
  link.on("fallback", ({ code }) => console.warn("avatar unavailable, the voice continues", code));
  link.on("audio-blocked", () => showClickToEnableSound(() => link.resumeAudio()));

  await room.connect(LIVEKIT_URL, participantToken);  // your LiveKit token (data publishing allowed)
  await room.localParticipant.setMicrophoneEnabled(true);
</script>
```

Requirements: `livekit-client` 2.9 or later (tested with 2.23.0), MeshLite web SDK 1.11.45
or later, HTTPS (or `http://localhost` with test keys). Do not subscribe the agent audio
yourself: the SDK plays the voice.

`attachLiveKit(room, options)` accepts `agentIdentity` (accept audio only from this
participant), `output` (`"auto"`, `"frame"` or `"page"`) and `fallback` (default `true`).
With `output: "auto"`, Firefox plays the voice in your page while the avatar animates the
lips in silence, so Firefox's echo cancellation hears it; other browsers play it in the
avatar frame.

### Fallback: the avatar never blocks the conversation

When the face cannot start (refused session, network, timeout), fails, or is stopped
(maximum duration, quota), the page plays the agent voice itself from the position already
heard, the agent keeps receiving playback events and interruptions, and `link` emits
`fallback` with an error `code`. Use `fallback: false` to stop instead (`failed` /
`stopped` events).

## Limits

- Maximum session duration: 2 hours.
- LiveKit recordings (egress) do not contain the agent voice, since no audio track is
  published.
- The MeshLite avatar is not a room participant: `avatar.avatar_identity` is the reserved
  name `meshlite-avatar`, which no participant uses (never the visitor), and
  `wait_for_join()` returns once the page has received its MeshLite session.

## Example app

[`examples/browser-avatar`](examples/browser-avatar) is a complete local demo: a LiveKit
agent that starts the MeshLite session, a small Python server that creates the LiveKit
participant token, and a page with the avatar.
Fill in its `.env` once, then one command does everything (virtual environment,
dependencies, `.env` check, agent and server together, browser, clean stop on Ctrl+C), on
Windows, macOS and Linux:

```bash
git clone https://github.com/meshlite-avatar/livekit-plugins-meshlite
cd livekit-plugins-meshlite/examples/browser-avatar
cp .env.example .env     # Windows: copy .env.example .env
# fill in .env: LiveKit, OpenAI (or Azure OpenAI), and your MeshLite test keys and avatar id
python run.py
```

See [its README](examples/browser-avatar/README.md) for the accounts to prepare and what
you should see.

### Pipecat bots (no LiveKit)

[`examples/pipecat-browser-avatar`](examples/pipecat-browser-avatar) gives a
[Pipecat](https://docs.pipecat.ai/) bot the same face, without LiveKit and without this
plugin: the page hands the bot's WebRTC audio track to the MeshLite web SDK with
`avatar.attachPipecat(client)`, and the bot itself needs no change. Same single command
(`python run.py`, Python 3.11 or later), with an OpenAI or Azure OpenAI realtime model:

```bash
cd livekit-plugins-meshlite/examples/pipecat-browser-avatar
cp .env.example .env     # Windows: copy .env.example .env
# fill in .env: OpenAI (or Azure OpenAI), and your MeshLite test keys and avatar id
python run.py
```

Step-by-step guide: [meshlite.io/docs#pipecat](https://meshlite.io/docs#pipecat).

## Development

```bash
pip install -e ".[test]"
pytest
```

The tests run offline with a fake room and check the exact protocol the MeshLite web SDK
implements.

## License

[Apache-2.0](LICENSE)
