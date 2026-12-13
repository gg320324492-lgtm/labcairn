/**
 * What every Skills surface reads, and the hook that reads it.
 *
 * **This file holds no component.** The provider that fills the context is
 * `SkillsProvider.tsx`; what is here is the shape the surfaces share — the
 * three read states, the round's selection, and the one hook — so that a
 * surface imports a type or the hook without importing the provider.
 *
 * **What the three read states are.** The list, the open skill's detail and
 * the papers a distillation may read are each either still being read, the
 * service's answer, or a failure; a fourth answer for the list is that
 * nobody is signed in, which is not a failure and not an empty library.
 */

import { createContext, useContext } from 'react'

import type { DistilSkillBody, ProjectCard, SkillDetail, SkillSummary } from '../api/generated'

/** What the list read answered, as the sidebar draws it. */
export type SkillsListState =
  | { readonly kind: 'signed-out' }
  | { readonly kind: 'loading' }
  | { readonly kind: 'failed' }
  | { readonly kind: 'ready'; readonly skills: readonly SkillSummary[] }

/** What the detail read answered, as the sheet draws it. */
export type SkillDetailState =
  | { readonly kind: 'loading' }
  | { readonly kind: 'failed'; readonly message: string; readonly notFound: boolean }
  | { readonly kind: 'ready'; readonly detail: SkillDetail }

/** What the papers read answered, as the distil dialog draws it. */
export type PapersState =
  | { readonly kind: 'loading' }
  | { readonly kind: 'failed'; readonly message: string }
  | { readonly kind: 'ready'; readonly papers: readonly ProjectCard[] }

/** The round the three pickers act on, as the service names it. */
export interface RoundSelection {
  readonly projectId: string
  readonly versionId: string
  /** The skill this round selected, or `null` when it selected none. */
  readonly skillId: string | null
}

/** The round's skill, named: what a chip shows beside the round's id. */
export interface RoundSkill {
  readonly skillId: string
  readonly name: string
  readonly version: number
}

/** What every Skills surface may read and do. */
export interface SkillsContextValue {
  /** The library, as the list read answered. */
  readonly list: SkillsListState
  /** Whether a person is signed in for this page. */
  readonly signedIn: boolean
  /**
   * The signed-in member's account id, or `null` when the page has no
   * account. The author contract (`scope.ts`) is read against it.
   */
  readonly me: string | null
  /** The skill whose detail is open, or `null`. */
  readonly selectedId: string | null
  /** The open skill's detail, or `null` when no sheet is open. */
  readonly detail: SkillDetailState | null
  /** Open one skill's detail. */
  readonly openSkill: (skillId: string) => void
  /** Put the detail sheet away and give the focus back to what opened it. */
  readonly closeSkill: () => void
  /** Whether the distil dialog is open. */
  readonly dialogOpen: boolean
  /** Which opening of the dialog this is; a new one starts with fresh choices. */
  readonly dialogGeneration: number
  /** Open the distil dialog. */
  readonly openDialog: () => void
  /** Put the distil dialog away. */
  readonly closeDialog: () => void
  /** The papers a distillation may read. */
  readonly papers: PapersState
  /** Read the papers again, after a refusal said one of them is gone. */
  readonly readPapers: () => void
  /** The round the pickers act on, or `null` when the service named none. */
  readonly round: RoundSelection | null
  /** The round's skill by name, or `null` when it has none this page can read. */
  readonly roundSkill: RoundSkill | null
  /** Whether a write is on its way to the service. */
  readonly writing: boolean
  /** Select a skill for the round, or clear the selection with `null`. */
  readonly selectRoundSkill: (skillId: string | null) => Promise<void>
  /** Archive one skill; the sheet draws the answer. */
  readonly archive: (skillId: string) => Promise<void>
  /** Distil a skill; on success the dialog closes and the new skill opens. */
  readonly distil: (body: DistilSkillBody) => Promise<void>
}

/** The answers that are the same on every render, so a derived state is stable. */
export const LIST_SIGNED_OUT: SkillsListState = { kind: 'signed-out' }
export const LIST_LOADING: SkillsListState = { kind: 'loading' }
export const LIST_FAILED: SkillsListState = { kind: 'failed' }
export const DETAIL_LOADING: SkillDetailState = { kind: 'loading' }
export const PAPERS_LOADING: PapersState = { kind: 'loading' }

/** The Skills library, for a surface drawn inside the provider. */
export const SkillsContext = createContext<SkillsContextValue | null>(null)

/** The Skills library, for a surface drawn inside the provider. */
export function useSkills(): SkillsContextValue {
  const value = useContext(SkillsContext)
  if (value === null) throw new Error('useSkills outside SkillsProvider')
  return value
}
