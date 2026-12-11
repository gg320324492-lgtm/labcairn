/**
 * The hosted model registry's contract, as the interface and the service
 * agreed it on 2026-12-11.
 *
 * **A reader picks a model by its display name.** The registry is the
 * service's own configuration; the interface reads it, lists what it holds
 * and sends the chosen model's id back. No base URL and no key is in the
 * answer and none is asked of the reader: the only field the interface
 * draws is the display name, and the only field it sends is the id.
 *
 * **The shape is generated from the service's OpenAPI document.** The
 * registry's route is declared today, so `GET /models` sits in `API_PATHS`
 * and the drift check in `api/paths.test.ts` covers it. This module keeps
 * the reader's own states and its runtime check of the wire's answer; the
 * model's fields come from the generated type.
 *
 * **A malformed answer is a failure, not a shorter list.** An entry the
 * interface cannot read is not drawn and not sent, and an answer that holds
 * one is reported as a failed read rather than quietly turned into a list
 * that is missing a model.
 */

import { api } from '../api/client'
import type { RegistryModelWire } from '../api/generated'
import { API_PATHS } from '../api/paths'

/** The protocols the registry holds an entry for. */
export type ModelProtocol = 'anthropic' | 'openai' | 'openai_compatible'

/** One model the registry holds, as the service's generated type declares it. */
export type RegistryModel = RegistryModelWire

/** What the registry read answered, as the pickers draw it. */
export type ModelsState =
  | { readonly kind: 'loading' }
  | { readonly kind: 'failed' }
  | { readonly kind: 'ready'; readonly models: readonly RegistryModel[] }

export const MODELS_LOADING: ModelsState = { kind: 'loading' }
export const MODELS_FAILED: ModelsState = { kind: 'failed' }

/** The protocols, as a set, so a value from the wire can be checked. */
const MODEL_PROTOCOLS: ReadonlySet<string> = new Set<ModelProtocol>([
  'anthropic',
  'openai',
  'openai_compatible',
])

/** Whether a value read from the wire is one registry model. */
export function isRegistryModel(value: unknown): value is RegistryModel {
  if (typeof value !== 'object' || value === null) return false
  const model = value as Record<string, unknown>
  return (
    typeof model.id === 'string' &&
    model.id !== '' &&
    typeof model.display_name === 'string' &&
    model.display_name !== '' &&
    typeof model.protocol === 'string' &&
    MODEL_PROTOCOLS.has(model.protocol) &&
    typeof model.available === 'boolean' &&
    (model.note === null || model.note === undefined || typeof model.note === 'string')
  )
}

/**
 * The models the registry holds.
 *
 * The answer is the service's own list, in its own order. An answer that is
 * not a list of registry models is a failed read.
 */
export async function readRegistryModels(): Promise<readonly RegistryModel[]> {
  const answer = await api.get<unknown>(API_PATHS.models)
  if (!Array.isArray(answer) || !answer.every(isRegistryModel)) {
    throw new Error('the model registry answered with something other than a list of models')
  }
  return answer.map((model) => ({ ...model, note: model.note ?? null }))
}

/**
 * What a request body carries to name the chosen model.
 *
 * `null` or an absent field says the reader chose none, which is the case
 * when the registry holds no available model. The service keeps its earlier
 * behaviour for those requests and resolves the choice when one is sent.
 */
export interface ModelChoice {
  readonly model_id?: string | null
}
