/** 节流：窗口内最多执行一次 fn，适合流式渲染。 */
export function createThrottled(fn: () => void, ms: number) {
  let timer: number | null = null;
  let pending = false;

  const run = () => {
    timer = null;
    if (!pending) return;
    pending = false;
    fn();
  };

  return {
    schedule(): void {
      pending = true;
      if (timer !== null) return;
      timer = window.setTimeout(run, ms);
    },
    cancel(): void {
      pending = false;
      if (timer !== null) {
        window.clearTimeout(timer);
        timer = null;
      }
    },
  };
}
