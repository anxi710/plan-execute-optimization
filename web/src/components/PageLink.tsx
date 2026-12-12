import { Link, useLocation, useResolvedPath, type LinkProps, type Location } from 'react-router-dom';

// Keep only the immediate source. Browser history holds earlier steps and their scroll positions.
export function pageState({ pathname, search, hash, state }: Location) {
  return {
    from: { pathname, search, hash },
    collection: pathname === '/experiments' || pathname === '/literature' ? { pathname, search } : state?.collection,
  };
}

export default function PageLink({ state, ...props }: LinkProps) {
  const location = useLocation();
  const samePage = useResolvedPath(props.to).pathname === location.pathname;
  const source = samePage ? location.state : pageState(location);
  return <Link replace={samePage} {...props} state={{ ...source, ...state }} />;
}
