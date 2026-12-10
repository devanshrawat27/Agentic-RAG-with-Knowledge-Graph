"use client";

import { motion } from "framer-motion";
import { Container, SectionHeading } from "./primitives";
import { DashboardPreview } from "./DashboardPreview";

export function ProductShowcase() {
  return (
    <section id="showcase" className="relative scroll-mt-24 py-16 md:py-24">
      <Container>
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-80px" }}
          transition={{ duration: 0.6 }}
        >
          <SectionHeading
            badge="Turn Information into Intelligence"
            title={
              <>
                More than Search —{" "}
                <span className="bg-gradient-to-r from-white to-white/55 bg-clip-text text-transparent">
                  Understand, Connect, Discover.
                </span>
              </>
            }
            description={
              <>
                TrueDocs doesn&apos;t just find text. It understands your
                documents, builds a knowledge graph, and gives you accurate,
                context-aware answers with sources.
              </>
            }
          />
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 40, scale: 0.98 }}
          whileInView={{ opacity: 1, y: 0, scale: 1 }}
          viewport={{ once: true, margin: "-80px" }}
          transition={{ duration: 0.8, ease: "easeOut", delay: 0.15 }}
          className="relative mt-14 md:mt-20"
        >
          {/* Subtle curved ambient halo behind the preview chassis */}
          <div className="pointer-events-none absolute -inset-x-8 -top-16 -bottom-10 rounded-[40px] bg-gradient-to-b from-white/[0.04] via-blue-500/[0.015] to-transparent blur-3xl -z-10" />

          <DashboardPreview />
        </motion.div>
      </Container>
    </section>
  );
}