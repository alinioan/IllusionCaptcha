export const views = ['home', 'about'] as const;

export type View = (typeof views)[number];

export const isView = (value: string): value is View =>
  views.includes(value as View);
