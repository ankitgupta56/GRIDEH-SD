declare module 'plotly.js-dist-min' {
  const plotly: {
    newPlot(target: HTMLDivElement, data: unknown[], layout: object, config: object): Promise<unknown>
    purge(target: HTMLDivElement): void
  }
  export default plotly
}
