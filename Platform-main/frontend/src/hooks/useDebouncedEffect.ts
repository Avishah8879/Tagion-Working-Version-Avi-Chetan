import {DependencyList, EffectCallback, useEffect} from "react";

export default function useDebouncedEffect(effect: EffectCallback, deps?: DependencyList, delay?: number) {
  useEffect(() => {
    let cleanup: ReturnType<EffectCallback>;

    const effectTimeout = setTimeout(() => {
      cleanup = effect();
    }, delay ?? 100);

    return () => {
      clearTimeout(effectTimeout);

      if (typeof cleanup === "function") {
        cleanup();
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...(deps || []), delay]);
}
