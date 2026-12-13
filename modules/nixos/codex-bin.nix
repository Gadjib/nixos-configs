{
  lib,
  stdenvNoCC,
  fetchurl,
  installShellFiles,
  jq,
  patchelf,
  stdenv,
  versionCheckHook,
}:

stdenvNoCC.mkDerivation (finalAttrs: {
  pname = "codex";
  version = "0.177.4";

  src = fetchurl {
    url = "https://github.com/openai/codex/releases/download/rust-v${finalAttrs.version}/codex-package-x86_64-unknown-linux-musl.tar.gz";
    hash = "sha256-VyPFHHFTLtSxT4QqE3ixZi7IkxZGE/Y5qmGmvbEySOk=";
  };

  nativeBuildInputs = [ installShellFiles jq patchelf ];
  dontUnpack = true;
  dontBuild = true;
  # Keep the upstream package layout and the checksummed runtime files intact.
  dontFixup = true;

  installPhase = ''
    runHook preInstall

    mkdir -p "$out"
    tar -xzf "$src" -C "$out"

    # The CLI is static, but the voice helper needs the NixOS glibc loader.
    voiceHost=codex-resources/voice/bin/codex-voice-host
    voiceManifest="$out/codex-resources/voice/manifest.json"
    patchelf --set-interpreter ${stdenv.cc.bintools.dynamicLinker} "$out/$voiceHost"
    read -r voiceHash _ < <(sha256sum "$out/$voiceHost")
    jq --arg path "$voiceHost" --arg hash "$voiceHash" \
      '.sha256[$path] = $hash' "$voiceManifest" > voice-manifest.json
    install -m644 voice-manifest.json "$voiceManifest"

    installShellCompletion --cmd codex \
      --bash <("$out/bin/codex" completion bash) \
      --fish <("$out/bin/codex" completion fish) \
      --zsh <("$out/bin/codex" completion zsh)

    runHook postInstall
  '';

  doInstallCheck = true;
  nativeInstallCheckInputs = [ versionCheckHook ];

  meta = {
    description = "OpenAI Codex CLI (official prebuilt release)";
    homepage = "https://github.com/openai/codex";
    license = lib.licenses.asl20;
    mainProgram = "codex";
    platforms = [ "x86_64-linux" ];
  };
})
