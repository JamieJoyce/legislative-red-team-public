// The names of the full fixtures, apart from the code that loads them, so the app can recognise
// one without the build taking in the demo files that fixture/full.ts reads.

export const FULL_FIXTURES = ['granite-full', 'baaja-full'] as const;
export type FullFixture = (typeof FULL_FIXTURES)[number];

export function isFullFixture(name: string | null): name is FullFixture {
  return !!name && (FULL_FIXTURES as readonly string[]).includes(name);
}
