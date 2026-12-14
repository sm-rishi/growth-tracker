import { useEffect, useState, type FormEvent } from "react";
import type { RuntimeModelSettings, ThemePreference } from "../types";
import { NativeDialog } from "./NativeDialog";

interface SettingsDialogProps {
  open: boolean;
  onClose: () => void;
  apiOnline: boolean;
  runtimeSettings: RuntimeModelSettings;
  themePreference: ThemePreference;
  systemIsDark: boolean;
  onSaveRuntime: (next: RuntimeModelSettings) => Promise<void>;
  onChangeTheme: (pref: ThemePreference) => void;
}

export function SettingsDialog({
  open,
  onClose,
  apiOnline,
  runtimeSettings,
  themePreference,
  systemIsDark,
  onSaveRuntime,
  onChangeTheme,
}: SettingsDialogProps) {
  const [provider, setProvider] = useState(runtimeSettings.provider);
  const [modelName, setModelName] = useState(runtimeSettings.model_name);
  const [baseUrl, setBaseUrl] = useState(runtimeSettings.openai_base_url);
  const [litertPath, setLitertPath] = useState(runtimeSettings.litert_model_path);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState("");

  useEffect(() => {
    setProvider(runtimeSettings.provider);
    setModelName(runtimeSettings.model_name);
    setBaseUrl(runtimeSettings.openai_base_url);
    setLitertPath(runtimeSettings.litert_model_path);
  }, [runtimeSettings]);

  const handleProviderChange = (nextProvider: "ollama" | "lmstudio" | "litert") => {
    setProvider(nextProvider);
    if (nextProvider === "ollama") {
      setBaseUrl("http://localhost:11434/v1");
    } else if (nextProvider === "lmstudio") {
      setBaseUrl("http://localhost:1234/v1");
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setFeedback("");
    try {
      await onSaveRuntime({
        provider,
        model_name: modelName.trim(),
        openai_base_url: baseUrl.trim(),
        litert_model_path: litertPath.trim(),
      });
      setFeedback("Local AI runtime settings saved.");
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Could not save settings.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <NativeDialog
      open={open}
      onClose={onClose}
      titleId="settings-dialog-title"
      title="Mentor & Appearance Settings"
    >
      <div className="form-stack">
        <fieldset style={{ border: "1px solid var(--border-color)", borderRadius: "12px", padding: "1rem" }}>
          <legend style={{ fontWeight: 700, paddingInline: "0.4rem" }}>
            Appearance Theme
          </legend>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem" }}>
            <label style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem", cursor: "pointer" }}>
              <input
                type="radio"
                name="theme_pref"
                value="system"
                checked={themePreference === "system"}
                onChange={() => onChangeTheme("system")}
              />
              System (Currently {systemIsDark ? "dark" : "light"})
            </label>
            <label style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem", cursor: "pointer" }}>
              <input
                type="radio"
                name="theme_pref"
                value="light"
                checked={themePreference === "light"}
                onChange={() => onChangeTheme("light")}
              />
              Light
            </label>
            <label style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem", cursor: "pointer" }}>
              <input
                type="radio"
                name="theme_pref"
                value="dark"
                checked={themePreference === "dark"}
                onChange={() => onChangeTheme("dark")}
              />
              Dark
            </label>
          </div>
        </fieldset>

        <form className="form-stack" onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="cfg-provider">Local / On-device Model Backend</label>
            <select
              id="cfg-provider"
              value={provider}
              onChange={(e) =>
                handleProviderChange(e.target.value as "ollama" | "lmstudio" | "litert")
              }
            >
              <option value="ollama">Ollama (LocalOpenAIAgentConfig)</option>
              <option value="lmstudio">LM Studio (LocalOpenAIAgentConfig)</option>
              <option value="litert">LiteRT On-Device (LiteRTAgentConfig)</option>
            </select>
            <span className="field-hint">
              Runs locally via Google Antigravity SDK without cloud API keys.
            </span>
          </div>

          {provider === "litert" ? (
            <div className="field">
              <label htmlFor="cfg-litert-path">LiteRT .litertlm checkpoint path</label>
              <input
                id="cfg-litert-path"
                type="text"
                value={litertPath}
                onChange={(e) => setLitertPath(e.target.value)}
              />
            </div>
          ) : (
            <>
              <div className="field">
                <label htmlFor="cfg-model-name">Model identifier</label>
                <input
                  id="cfg-model-name"
                  type="text"
                  value={modelName}
                  onChange={(e) => setModelName(e.target.value)}
                  required
                />
              </div>
              <div className="field">
                <label htmlFor="cfg-base-url">OpenAI-compatible base URL</label>
                <input
                  id="cfg-base-url"
                  type="url"
                  value={baseUrl}
                  onChange={(e) => setBaseUrl(e.target.value)}
                  required
                />
              </div>
            </>
          )}

          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "0.75rem" }}>
            <span role="status" aria-live="polite" className="field-hint">
              {feedback ||
                (apiOnline
                  ? "Connected to Python backend."
                  : "Python API offline — start `python -m growth_mentor.server` to apply backend settings.")}
            </span>
            <button type="submit" className="btn btn-primary" disabled={saving || !apiOnline}>
              {saving ? "Saving..." : "Save Runtime"}
            </button>
          </div>
        </form>
      </div>
    </NativeDialog>
  );
}
