import type { PropsWithChildren, ReactNode } from "react";

interface SectionCardProps extends PropsWithChildren {
  eyebrow: string;
  title: string;
  description: string;
  action?: ReactNode;
}

export function SectionCard({ eyebrow, title, description, action, children }: SectionCardProps) {
  return (
    <section className="section-card">
      <div className="section-card__header">
        <div>
          <p className="section-card__eyebrow">{eyebrow}</p>
          <h2>{title}</h2>
          <p className="section-card__description">{description}</p>
        </div>
        {action ? <div className="section-card__action">{action}</div> : null}
      </div>
      {children}
    </section>
  );
}
