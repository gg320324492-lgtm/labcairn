/**
 * What every Skills surface reads, and the hook that reads it.
 *
 * **This file holds no component.** The provider that fills the context is
 * `SkillsProvider.tsx`; what is here is the shape the surfaces share — the
 * three read states, the round's selection, and the one hook — so that a
 * surface imports a type or the hook without importing the provider.
 *
 * **What the three read states are.** The list, the open skill's detail and
 * the paper projects the frame may act on are each either still being read,
 * the service's answer, or a failure; a fourth answer for the list is that
 * nobody is signed in, which is not a failure and not an empty library.
 */

import { createContext, useContext } from 'react'

import type { ProjectCard, SkillDetail, SkillSummary, SkillVersionEntry } from '../api/generated'
import type { WorkspaceListed } from './api'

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

/** What the paper-project read answered, as the rail and the composer draw it. */
export type PapersState =
  | { readonly kind: 'loading' }
  | { readonly kind: 'failed'; readonly message: string }
  | { readonly kind: 'ready'; readonly papers: readonly ProjectCard[] }

/**
 * What the organization's workspace read answered.
 *
 * **A refusal is not a failure here.** The workspace list is the design's
 * route (`GET /workspaces`, design §4.2) and the service does not serve it
 * yet; the home that draws the groups treats an absent list as *one
 * workspace, named by the cards' own `workspace_id`*, which is the
 * one-workspace case today. So a read that failed is the same answer as a
 * read that was never possible, and neither is an error the page shows: the
 * cards still draw, grouped the way the fallback groups them.
 */
export type WorkspacesState =
  | { readonly kind: 'idle' }
  | { readonly kind: 'ready'; readonly workspaces: readonly WorkspaceListed[] }

/**
 * What the open skill's version-history read answered.
 *
 * **The route is served.** `GET /skills/{id}/versions` answers the full
 * chain, so a failure is a failure of that read and not an absent route: the
 * sheet draws the service's own message rather than inventing a one-entry
 * history from the detail it already holds.
 */
export type SkillVersionsState =
  | { readonly kind: 'loading' }
  | { readonly kind: 'failed'; readonly message: string }
  | { readonly kind: 'ready'; readonly versions: readonly SkillVersionEntry[] }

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
  /** The paper projects the frame may act on, newest first. */
  readonly papers: PapersState
  /**
   * Whether `papers` is the open workspace's scoped answer rather than the
   * store-wide listing. The home groups only the open workspace when true.
   */
  readonly papersScoped: boolean
  /**
   * The organization's workspaces, as the home's groups read them. `idle`
   * until the (design-declared) read answers, or forever when it never does
   * — the home groups by the cards' own `workspace_id` either way.
   */
  readonly workspaces: WorkspacesState
  /**
   * The open skill's version history, newest first. It is still loading
   * until the service answers, and a failed read carries the service's own
   * message rather than falling back to the current version.
   */
  readonly versions: SkillVersionsState
  /** Read the paper projects again. */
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
  /** Whether a download is on its way to the browser. */
  readonly downloading: boolean
  /** Download one server-provided skill as the service names and serves it. */
  readonly download: (skill: SkillDetail) => Promise<void>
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
