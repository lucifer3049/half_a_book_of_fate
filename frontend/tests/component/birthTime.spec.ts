/**
 * T233（birthTime）：讀取出生時間與判斷上午／下午（FR-076；SC-025；US9 #8；
 * contracts/ui-easy-input.md §3）。
 *
 * 操作次序表逐列抄自契約 §3；規則 1～6 的邊界另以手寫例子補齊。`type` 一次換掉整段文字，
 * `keys` 逐鍵輸入（先清空），與真實打字的中間狀態相同。
 */
import { describe, expect, it } from 'vitest';
import {
  EMPTY_CLOCK,
  SHICHEN_CHOICES,
  chooseHalf,
  clockStatus,
  readClock,
  typeClock,
  type ClockEntry,
  type Half,
} from '../../src/components/bazi/birthTime';

type Step = (entry: ClockEntry) => ClockEntry;

const type =
  (text: string): Step =>
  (entry) =>
    typeClock(entry, text);
const choose =
  (half: Half): Step =>
  (entry) =>
    chooseHalf(entry, half);
const keys =
  (text: string): Step =>
  (entry) =>
    [...text].reduce(
      (current, _, i) => typeClock(current, text.slice(0, i + 1)),
      typeClock(entry, ''),
    );

function run(...steps: Step[]): ClockEntry {
  return steps.reduce((entry, step) => step(entry), EMPTY_CLOCK);
}

/** 讀到的 `HH:MM`；還讀不出來時為 null。 */
function clockOf(entry: ClockEntry): string | null {
  const time = readClock(entry);
  if (time?.precision !== 'minute') return null;
  return [time.hour, time.minute].map((part) => String(part).padStart(2, '0')).join(':');
}

describe('操作次序（契約 §3 的表）', () => {
  it('選下午 → 0630：18:30', () => {
    expect(clockOf(run(choose('pm'), type('0630')))).toBe('18:30');
  });

  it('選下午 → 逐鍵輸入 0530：前三步都還沒打完，最後 17:30', () => {
    let entry = run(choose('pm'));
    for (const text of ['0', '05', '053']) {
      entry = typeClock(entry, text);
      expect(clockOf(entry), text).toBeNull();
      expect(clockStatus(entry, false).text, text).toBe(
        '直接打數字，630 就是 6:30；也可以打 1830。',
      );
    }
    expect(clockOf(typeClock(entry, '0530'))).toBe('17:30');
  });

  it('0630 → 選下午：18:30', () => {
    expect(clockOf(run(type('0630'), choose('pm')))).toBe('18:30');
  });

  it('0630（沒選過）：06:30，自動選上午', () => {
    const entry = run(type('0630'));
    expect(clockOf(entry)).toBe('06:30');
    expect(entry.half).toBe('am');
  });

  it('0630（自動選上午）→ 改成 630：重新要求選', () => {
    const entry = run(type('0630'), type('630'));
    expect(clockOf(run(type('0630')))).toBe('06:30');
    expect(entry.half).toBeNull();
    expect(clockOf(entry)).toBeNull();
  });

  it('選上午 → 630 → 改成 730：07:30', () => {
    expect(clockOf(run(choose('am'), type('630'), type('730')))).toBe('07:30');
  });

  it('選上午 → 1830：18:30，自動選下午', () => {
    const entry = run(choose('am'), type('1830'));
    expect(clockOf(entry)).toBe('18:30');
    expect(entry.half).toBe('pm');
  });

  it('選上午 → 1830 → 改成 630：重新要求選', () => {
    expect(clockOf(run(choose('am'), type('1830')))).toBe('18:30');
    expect(run(choose('am'), type('1830'), type('630')).half).toBeNull();
  });

  it('1830 → 選上午：06:30，文字改為 6:30', () => {
    const entry = run(type('1830'), choose('am'));
    expect(clockOf(entry)).toBe('06:30');
    expect(entry.text).toBe('6:30');
  });

  it('0030 → 選下午：12:30，文字改為 12:30', () => {
    const entry = run(type('0030'), choose('pm'));
    expect(clockOf(entry)).toBe('12:30');
    expect(entry.text).toBe('12:30');
  });

  it('1230：要求選；上午為 00:30，下午為 12:30', () => {
    expect(clockStatus(run(type('1230')), false).text).toBe('12:30，請選上午或下午。');
    expect(clockOf(run(type('1230')))).toBeNull();
    expect(clockOf(run(type('1230'), choose('am')))).toBe('00:30');
    expect(clockOf(run(type('1230'), choose('pm')))).toBe('12:30');
  });
});

describe('選過的上午／下午被 24 小時制取代後，要重新選（契約 §3 規則 5；QA-003）', () => {
  it.each([
    ['選下午 → 1830 → 0630', [choose('pm'), type('1830'), type('0630')], '6:30'],
    ['選下午 → 0030 → 0930', [choose('pm'), type('0030'), type('0930')], '9:30'],
    ['選上午 → 1830 → 0630', [choose('am'), type('1830'), type('0630')], '6:30'],
    ['選下午 → 1830 → 清空 → 逐鍵 0630', [choose('pm'), type('1830'), keys('0630')], '6:30'],
    [
      '選下午 → 1030，在欄位中段改成 0930',
      [choose('pm'), ...['1030', '030', '0030', '030', '0930'].map(type)],
      '9:30',
    ],
  ] as const)('%s', (_, steps, clock) => {
    const entry = run(...steps);
    expect(clockOf(entry)).toBeNull();
    expect(clockStatus(entry, false).text).toBe(`${clock}，請選上午或下午。`);
  });

  it('重新選了就照選的；之後改寫法也沿用', () => {
    const entry = run(choose('pm'), type('1830'), type('0630'), choose('pm'));
    expect(clockOf(entry)).toBe('18:30');
    expect(clockOf(run(() => entry, type('0730')))).toBe('19:30');
  });

  it('從來沒選過：1830 改成 0630 仍自動選上午', () => {
    expect(clockOf(run(type('1830'), type('0630')))).toBe('06:30');
  });

  it('任意逐鍵增刪：讀到的不是使用者選的那一半時，文字必定是 24 小時制', () => {
    // 固定種子的隨機序列，每次執行都相同。
    let seed = 20261225;
    const random = (limit: number): number => {
      seed = (seed * 48271) % 2147483647;
      return seed % limit;
    };
    const flips: string[] = [];
    let readCount = 0;
    for (let round = 0; round < 2000; round += 1) {
      let chosen: Half = random(2) === 0 ? 'am' : 'pm';
      let entry = run(choose(chosen));
      const history: string[] = [chosen];
      for (let step = 0; step < 30; step += 1) {
        const { text } = entry;
        const at = random(text.length + 1);
        const action = random(20);
        if (action === 0) {
          chosen = random(2) === 0 ? 'am' : 'pm';
          entry = chooseHalf(entry, chosen);
          history.push(chosen);
        } else {
          const isDeletion = action < 9 || text.length > 4;
          const inserted = isDeletion ? '' : '0012356789:'[random(11)]!;
          entry = typeClock(
            entry,
            text.slice(0, at) + inserted + text.slice(at + (inserted ? 0 : 1)),
          );
          history.push(entry.text);
        }
        const clock = clockOf(entry);
        if (clock === null) continue;
        readCount += 1;
        const isWrittenIn24Hours = /^(00?|1[3-9]|2[0-3]):?\d{2}$/.test(entry.text);
        const half = Number(clock.slice(0, 2)) < 12 ? 'am' : 'pm';
        if (!isWrittenIn24Hours && half !== chosen) flips.push(`${history.join(' ')} → ${clock}`);
      }
    }
    expect(readCount).toBeGreaterThan(5000);
    expect(flips.slice(0, 3)).toEqual([]);
  });
});

describe('逐鍵輸入（契約 §3 規則 3）', () => {
  it('選下午後逐鍵打 0100～0959，全部維持下午', () => {
    const wrong: string[] = [];
    for (let hour = 1; hour <= 9; hour += 1) {
      for (let minute = 0; minute < 60; minute += 1) {
        const mm = String(minute).padStart(2, '0');
        const clock = clockOf(run(choose('pm'), keys(`0${hour}${mm}`)));
        if (clock !== `${hour + 12}:${mm}`) wrong.push(`0${hour}${mm} → ${clock}`);
      }
    }
    expect(wrong).toEqual([]);
  });

  it('逐鍵打 1830、2005、0030：結果與一次貼上相同', () => {
    expect(clockOf(run(keys('1830')))).toBe('18:30');
    expect(clockOf(run(choose('am'), keys('2005')))).toBe('20:05');
    expect(clockOf(run(choose('pm'), keys('0030')))).toBe('00:30');
  });

  it('自動選的下午在刪字時就清掉，重打 630 要重新選', () => {
    const entry = run(keys('1830'), type('183'), type('18'), type(''), keys('630'));
    expect(clockOf(run(keys('1830')))).toBe('18:30');
    expect(entry.half).toBeNull();
  });

  it('重新點選 24 小時制寫法改寫後的另一半：照選的', () => {
    expect(clockOf(run(type('1830'), choose('am'), choose('pm')))).toBe('18:30');
  });
});

describe('接受的寫法（契約 §3 規則 1）', () => {
  it.each([
    ...['630', '6:30', '6.30', '6點30分', '6點30', '６：３０', ' 6 : 30 ', '６３０'],
    ...['0630', '06:30'],
  ])('選上午後「%s」是 06:30', (text) => {
    expect(clockOf(run(choose('am'), type(text)))).toBe('06:30');
  });

  it.each([
    ['0:30', '00:30'],
    ['00:30', '00:30'],
    ['0000', '00:00'],
    ['1300', '13:00'],
    ['2359', '23:59'],
  ])('24 小時制「%s」不必選就是 %s', (text, clock) => {
    expect(clockOf(run(type(text)))).toBe(clock);
  });

  it.each(['', '6', '12', '053', '6:3', '6.5', '6點', '12:'])('「%s」還沒打完', (text) => {
    const entry = run(choose('am'), type(text));
    expect(clockOf(entry)).toBeNull();
    for (const hasLeft of [false, true]) {
      expect(clockStatus(entry, hasLeft)).toEqual({
        isRead: false,
        text: '直接打數字，630 就是 6:30；也可以打 1830。',
      });
    }
  });

  it.each(['670', '6:60', '2400', '24:00', '1860', '18300', '六點半', '6:30 AM', '-630'])(
    '「%s」讀不懂',
    (text) => {
      const entry = run(choose('am'), type(text));
      expect(clockOf(entry)).toBeNull();
      expect(clockStatus(entry, false)).toEqual({
        isRead: false,
        text: '這個時間讀不懂，請檢查幾點幾分。',
      });
    },
  );

  it('「183」可能是 1830 還沒打完：離開欄位才說讀不懂', () => {
    const entry = run(type('183'));
    expect(clockStatus(entry, false).text).toBe('直接打數字，630 就是 6:30；也可以打 1830。');
    expect(clockStatus(entry, true).text).toBe('這個時間讀不懂，請檢查幾點幾分。');
  });
});

describe('欄位下方的文字（契約 §3）', () => {
  it.each([
    ['0030', '半夜 12:30（這一天剛開始）'],
    ['0:00', '半夜 12:00（這一天剛開始）'],
    ['0100', '凌晨 1:00'],
    ['0459', '凌晨 4:59'],
    ['0500', '上午 5:00'],
    ['0630', '上午 6:30'],
    ['1300', '下午 1:00'],
    ['1759', '下午 5:59'],
    ['1800', '晚上 6:00'],
    ['1830', '晚上 6:30'],
    ['2359', '晚上 11:59'],
  ])('「%s」：%s', (text, expected) => {
    expect(clockStatus(run(type(text)), false)).toEqual({ isRead: true, text: expected });
  });

  it.each([
    ['am', '1159', '上午 11:59'],
    ['pm', '1200', '中午 12:00'],
    ['pm', '1259', '中午 12:59'],
  ] as const)('選 %s 再打 %s：%s', (half, text, expected) => {
    expect(clockStatus(run(choose(half), type(text)), false).text).toBe(expected);
  });

  it('缺上午或下午：寫出讀到的幾點幾分並要求選', () => {
    expect(clockStatus(run(type('630')), false)).toEqual({
      isRead: false,
      text: '6:30，請選上午或下午。',
    });
  });
});

it('時辰選單：時間在前，次序與送出值不變', () => {
  expect(SHICHEN_CHOICES.map(({ label }) => label)).toEqual([
    '完全不知道',
    '00:00–01:00（早子時）',
    '01:00–03:00（丑時）',
    '03:00–05:00（寅時）',
    '05:00–07:00（卯時）',
    '07:00–09:00（辰時）',
    '09:00–11:00（巳時）',
    '11:00–13:00（午時）',
    '13:00–15:00（未時）',
    '15:00–17:00（申時）',
    '17:00–19:00（酉時）',
    '19:00–21:00（戌時）',
    '21:00–23:00（亥時）',
    '23:00–24:00（晚子時）',
  ]);
  expect(SHICHEN_CHOICES.map(({ input }) => ('branch' in input ? input.branch : null))).toEqual([
    ...[null, 0, 1, 2, 3, 4, 5, 6],
    ...[7, 8, 9, 10, 11, 0],
  ]);
});
