/**
 * Duck-typed OpenFeature KillSwitchStore adapter for EU AI Act Art. 14(4)(e).
 * Compatible with `@openfeature/server-sdk` (LaunchDarkly, Flagsmith, PostHog, Statsig, etc.).
 */
import type { KillSwitchStore } from "../../toolkits/typescript/src/oversight.ts";

export interface OpenFeatureSyncLikeClient {
  getBooleanValue(flagKey: string, defaultValue: boolean, context?: Record<string, unknown>): boolean;
}

export interface OpenFeatureKillSwitchOptions {
  client: OpenFeatureSyncLikeClient;
  flagKey: string;
  evaluationContext?: Record<string, unknown>;
  failClosed?: boolean;
  defaultReason?: string;
}

export class OpenFeatureKillSwitchStore implements KillSwitchStore {
  readonly client: OpenFeatureSyncLikeClient;
  readonly flagKey: string;
  readonly evaluationContext?: Record<string, unknown>;
  readonly failClosed: boolean;
  readonly defaultReason: string;
  private localOverride: { active: boolean; reason: string | null } | null = null;

  constructor(options: OpenFeatureKillSwitchOptions) {
    this.client = options.client;
    this.flagKey = options.flagKey;
    this.evaluationContext = options.evaluationContext;
    this.failClosed = options.failClosed ?? true;
    this.defaultReason = options.defaultReason ?? "Kill switch active via OpenFeature flag";
  }

  getState(): { active: boolean; reason: string | null } {
    if (this.localOverride) {
      return this.localOverride;
    }
    try {
      const defaultVal = this.failClosed;
      const active = Boolean(
        this.client.getBooleanValue(this.flagKey, defaultVal, this.evaluationContext),
      );
      return { active, reason: active ? this.defaultReason : null };
    } catch (err) {
      if (this.failClosed) {
        return {
          active: true,
          reason: `Fail-closed Art. 14 kill switch triggered (flag provider error: ${String(err)})`,
        };
      }
      return { active: false, reason: null };
    }
  }

  setState(active: boolean, reason: string | null): void {
    this.localOverride = active ? { active: true, reason } : null;
  }
}
