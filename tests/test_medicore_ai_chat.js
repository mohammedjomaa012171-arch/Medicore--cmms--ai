"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const {
  AZURE_OPENAI_API_VERSION,
  azureOpenAIRequestConfig,
  buildModelRequest,
  conversationMessages,
  handleComment,
  isAuthorizedTrigger,
  redactSensitivePatterns,
  responseMarker,
  SYSTEM_PROMPT
} = require("../.github/scripts/medicore-ai-chat.js");

const owner = "medicore-founder";

function makeEvent(overrides = {}) {
  const comment = {
    id: 501,
    body: "@medicore-ai السلام عليكم، هل أنت جاهز؟",
    author_association: "OWNER",
    user: { login: owner, type: "User" },
    ...overrides.comment
  };
  return {
    repository: { owner: { login: owner } },
    issue: { number: 42, title: "MediCore AI conversation" },
    comment,
    ...overrides.event
  };
}

function makeHarness({
  comments = [],
  env = {
    AZURE_OPENAI_ENDPOINT: "https://medicore-resource.openai.azure.com",
    AZURE_OPENAI_DEPLOYMENT: "meme-chat",
    AZURE_OPENAI_API_KEY: "test-key"
  },
  fetchImpl = globalThis.fetch,
  timeoutMs
} = {}) {
  const posted = [];
  const errors = [];
  const infos = [];
  const failures = [];
  const event = makeEvent();
  const github = {
    rest: {
      issues: {
        async listComments() {
          return { data: comments };
        },
        async createComment(input) {
          posted.push(input);
          return { data: input };
        }
      }
    }
  };
  const core = {
    info: (message) => infos.push(message),
    error: (message) => errors.push(message),
    setFailed: (message) => failures.push(message)
  };
  return {
    event,
    posted,
    errors,
    infos,
    failures,
    async run() {
      await handleComment({
        github,
        context: {
          payload: event,
          repo: { owner: "owner", repo: "Medicore--cmms--ai" },
          issue: { number: 42 }
        },
        core,
        env,
        fetchImpl,
        timeoutMs
      });
    }
  };
}

test("only trusted non-bot issue comments mentioning the assistant are eligible", () => {
  assert.equal(isAuthorizedTrigger(makeEvent()), true);
  assert.equal(isAuthorizedTrigger(makeEvent({
    comment: { author_association: "NONE" }
  })), false);
  assert.equal(isAuthorizedTrigger(makeEvent({
    comment: { user: { login: "actions[bot]", type: "Bot" } }
  })), false);
  assert.equal(isAuthorizedTrigger(makeEvent({
    comment: { body: "hello" }
  })), false);
  assert.equal(isAuthorizedTrigger(makeEvent({
    event: { issue: { number: 42, pull_request: { url: "..." } } }
  })), false);
});

test("builds a constrained Azure OpenAI deployment URL and keeps its key out of the URL", () => {
  const config = azureOpenAIRequestConfig({
    AZURE_OPENAI_ENDPOINT: "https://medicore-resource.openai.azure.com/",
    AZURE_OPENAI_DEPLOYMENT: "meme chat",
    AZURE_OPENAI_API_KEY: "test-key"
  });

  assert.equal(
    config.url,
    `https://medicore-resource.openai.azure.com/openai/deployments/meme%20chat/chat/completions?api-version=${AZURE_OPENAI_API_VERSION}`
  );
  assert.equal(config.headers["api-key"], "test-key");
  assert.equal(config.headers["Content-Type"], "application/json");
  assert.doesNotMatch(config.url, /test-key/);
  assert.equal(azureOpenAIRequestConfig({
    AZURE_OPENAI_ENDPOINT: "https://medicore-resource.openai.azure.com/path",
    AZURE_OPENAI_DEPLOYMENT: "deployment",
    AZURE_OPENAI_API_KEY: "test-key"
  }), null);
  assert.equal(azureOpenAIRequestConfig({
    AZURE_OPENAI_ENDPOINT: "http://medicore-resource.openai.azure.com",
    AZURE_OPENAI_DEPLOYMENT: "deployment",
    AZURE_OPENAI_API_KEY: "test-key"
  }), null);
});

test("builds Arabic/English project context and same-Issue memory", () => {
  const priorComments = [
    {
      id: 450,
      body: "We decided to keep predictive AI out of the MVP.",
      author_association: "OWNER",
      user: { login: owner, type: "User" }
    },
    {
      id: 480,
      body: "**MediCore AI**\n\nمرحبا.\n\n<!-- medicore-ai-response-to:449 -->",
      author_association: "NONE",
      user: { login: "github-actions[bot]", type: "Bot" }
    }
  ];
  const messages = conversationMessages(
    priorComments,
    makeEvent().comment,
    owner
  );
  const contents = messages.map((message) => message.content).join("\n");
  assert.match(SYSTEM_PROMPT, /MediCore MEME/);
  assert.match(contents, /README\.md/);
  assert.match(contents, /app\.py/);
  assert.match(contents, /We decided to keep predictive AI out of the MVP/);
  assert.match(contents, /MediCore AI reply/);
  assert.match(contents, /السلام عليكم/);
  assert.match(contents, /Repository owner \/ founder: @medicore-founder/);
  assert.equal(messages[messages.length - 1].role, "user");
  const request = JSON.parse(buildModelRequest(messages));
  assert.equal(request.messages[0].role, "system");
  assert.equal(request.messages[0].content, SYSTEM_PROMPT);
  assert.equal(request.temperature, 0.2);
  assert.equal(request.max_tokens, 900);
  assert.equal("model" in request, false);
});

test("redacts common credentials and personal contact details before use", () => {
  const redacted = redactSensitivePatterns(
    "Bearer nonsecretvalue token=secretvalue email founder@example.com phone +1 555 123 4567"
  );
  assert.doesNotMatch(redacted, /nonsecretvalue|secretvalue|founder@example\.com|\+1 555/);
  assert.match(redacted, /Bearer \[REDACTED\]/);
  assert.match(redacted, /\[REDACTED_EMAIL\]/);
  assert.match(redacted, /\[REDACTED_PHONE\]/);
});

test("posts Azure setup requirements without attempting a model call when config is absent", async () => {
  let called = false;
  const harness = makeHarness({
    env: {},
    fetchImpl: async () => {
      called = true;
      throw new Error("should not be called");
    }
  });

  await harness.run();

  assert.equal(called, false);
  assert.match(harness.posted[0].body, /AZURE_OPENAI_ENDPOINT/);
  assert.match(harness.posted[0].body, /AZURE_OPENAI_DEPLOYMENT/);
  assert.match(harness.posted[0].body, /AZURE_OPENAI_API_KEY/);
  assert.match(harness.posted[0].body, /Never put an API key in an Issue/);
});

test("does not produce a second response for a comment with an existing marker", async () => {
  let called = false;
  const harness = makeHarness({
    comments: [{
      id: 999,
      body: `previous reply ${responseMarker(501)}`
    }],
    fetchImpl: async () => {
      called = true;
      throw new Error("should not be called");
    }
  });

  await harness.run();

  assert.equal(called, false);
  assert.equal(harness.posted.length, 0);
  assert.match(harness.infos[0], /duplicate/);
});

test("bounds oversized comments before sending them to the model", async () => {
  let called = false;
  const harness = makeHarness({
    env: {},
    fetchImpl: async () => {
      called = true;
      throw new Error("should not be called");
    }
  });
  harness.event.comment.body = `@medicore-ai ${"x".repeat(6100)}`;

  await harness.run();

  assert.equal(called, false);
  assert.match(harness.posted[0].body, /under 6000 characters/);
});

test("handles model errors without exposing response bodies", async () => {
  const harness = makeHarness({
    fetchImpl: async () => new Response("sensitive provider detail", { status: 401 })
  });

  await harness.run();

  assert.match(harness.posted[0].body, /could not reply/);
  assert.doesNotMatch(harness.posted[0].body, /sensitive provider detail/);
  assert.deepEqual(harness.failures.length, 1);
  assert.doesNotMatch(harness.errors.join(" "), /sensitive provider detail|test-key/);
});

test("aborts a model request at the configured timeout", async () => {
  const harness = makeHarness({
    timeoutMs: 10,
    fetchImpl: async (_url, options) => new Promise((_resolve, reject) => {
      options.signal.addEventListener("abort", () => {
        const error = new Error("aborted");
        error.name = "AbortError";
        reject(error);
      });
    })
  });

  await harness.run();

  assert.match(harness.posted[0].body, /timed out/);
  assert.deepEqual(harness.failures, ["The model request timed out."]);
});
