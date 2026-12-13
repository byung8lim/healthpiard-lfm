import React from 'react';
export default function Panel({ title, children, style }: {title:string;children:React.ReactNode;style?:React.CSSProperties}) { return <section className="panel" style={style}><h2>{title}</h2>{children}</section>; }
