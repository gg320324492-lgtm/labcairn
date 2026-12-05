/**
 * The interface's own words, in Chinese.
 *
 * **Why the words are here and not beside the markup.** Three reasons, and
 * each is a rule this tree already holds rather than a preference. The
 * vocabulary is one list (`docs/design/ui-spec-2026-12-05.md` §8), so a
 * reader checking a label against it opens one file. The English second
 * layer (§3.3, off by default) is a second table beside the first rather
 * than a second string at every place the markup names something. And the
 * tree accounts for every Han character it carries, file by file
 * (`scripts/cjk_ceilings.py`), so the words a reader sees are held where
 * that accounting can see all of them at once.
 *
 * **What is not here.** The reused panels keep their own English strings
 * until the order of work reaches them (ui-spec §11, step 8); they are not
 * translated piecemeal, because a half-translated screen reads worse than
 * either language whole. Fixed strings that come from the service —
 * identifiers, hashes, version ids, route names — are shown as they are and
 * are not translated anywhere.
 */

import type { WorkbenchPhase } from '../views/stageFeedback'

/**
 * The six phases' names, in the order a round runs.
 *
 * The rail shows the code's own six, because those are the six whose state
 * can be read from the service today; the plan's two other vocabularies for
 * "the six phases" disagree with them and with each other (ui-spec §7.2).
 */
export const PHASE_NAMES: Readonly<Record<WorkbenchPhase, string>> = {
  import: '导入',
  locate: '定位',
  suggest: '生成',
  review: '审阅',
  apply: '应用',
  deliver: '交付',
}

/**
 * How a phase stands, in the words a reader acts on.
 *
 * `unknown` is not the service's word: it is what the rail says when the
 * service has answered with no plan at all, so that no phase is claimed
 * where none was named.
 */
export const PHASE_STATES = {
  pending: '等待',
  active: '进行中',
  completed: '已完成',
  unknown: '未认定',
} as const

/** The words the frame and the four screens draw. */
export const TEXT = {
  frame: {
    serviceUnanswered: '本地服务未应答：',
    serviceRefused: '服务拒绝了这次操作：',
    renderReport: '渲染报告',
    renderingReport: '正在渲染…',
    sessionToken:
      '会话令牌只保存在本页内存中，并作为请求头发送。它不在 URL 里，不在 DOM 里，也不在任何日志里。',
    sessionTokenPath: (path: string): string => `服务把它写到了 ${path}。`,
    localOnly: '本页面只与本地服务通信，不加载远程字体、远程脚本或统计分析。',
    readAgain:
      '事件面板读取服务的事件流，并说明连接状态；本页其余内容显示服务所答的任务现状，并在发生变化时重新读取。',
  },
  topBar: {
    switcher: '切换文稿',
    allManuscripts: '查看全部文稿',
    record: '记录',
    settings: '设置',
  },
  rail: {
    label: '任务进度',
    current: (name: string, state: string): string => `当前阶段：${name}（${state}）`,
    none: '尚未认定任何阶段——服务还没有返回计划。',
  },
  sheet: {
    title: '记录',
    close: '关闭',
  },
  settings: {
    title: '设置',
    close: '关闭',
  },
  manuscripts: {
    remaining: (count: number): string => `还剩 ${count} 条`,
    allHandled: '已全部处理',
  },
} as const
