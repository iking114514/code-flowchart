import { useMemo, useEffect, useCallback, useRef } from 'react';
import {
  ReactFlow,
  Controls,
  Background,
  MiniMap,
  useNodesState,
  useEdgesState,
  type Node,
  type Edge,
  Handle,
  Position,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import dagre from 'dagre';
import type { FlowchartData, FlowchartEdge } from '../types';
import { toPng, toSvg } from 'html-to-image';

// --- Node shapes & colors ---
const SHAPE_COLORS: Record<string, string> = {
  start:    '#22c55e',
  end:      '#ef4444',
  process:  '#3b82f6',
  decision: '#f59e0b',
  io:       '#6b7280',
};

// --- Custom node ---
function CustomNode({ data }: { data: { label: string; nodeType: string } }) {
  const color = SHAPE_COLORS[data.nodeType] || '#3b82f6';
  const label = data.label || '...';
  const isDecision = data.nodeType === 'decision';
  const isEnd = data.nodeType === 'end';
  const isStart = data.nodeType === 'start';
  const isIo = data.nodeType === 'io';

  return (
    <div
      style={{
        border: `2px solid ${color}`,
        borderRadius: (isStart || isEnd) ? '50px' : '6px',
        padding: isDecision ? '18px 4px' : '8px 14px',
        minWidth: isDecision ? 110 : 80,
        maxWidth: 200,
        textAlign: 'center',
        fontSize: 11,
        fontWeight: 600,
        color: '#1e293b',
        background: '#fff',
        wordBreak: 'break-word',
        clipPath: isDecision
          ? 'polygon(50% 0%, 100% 50%, 50% 100%, 0% 50%)'
          : isIo
          ? 'polygon(12% 0%, 100% 0%, 88% 100%, 0% 100%)'
          : 'none',
        boxShadow: '0 1px 3px rgba(0,0,0,0.12)',
        lineHeight: 1.3,
      }}
    >
      {label}
      <Handle type="target" position={Position.Top} style={{ background: color }} />
      <Handle type="source" position={Position.Bottom} style={{ background: color }} />
    </div>
  );
}

const nodeTypes = { custom: CustomNode };

// --- dagre DAG layout ---
function dagreLayout(
  flowNodes: FlowchartData['nodes'],
  flowEdges: FlowchartData['edges']
): { nodes: Node[]; edges: Edge[] } {
  const g = new dagre.graphlib.Graph();
  g.setDefaultEdgeLabel(() => ({}));
  g.setGraph({ rankdir: 'TB', nodesep: 50, ranksep: 80, marginx: 40, marginy: 40 });

  // Set node sizes
  for (const n of flowNodes) {
    const w = n.type === 'decision' ? 140 : n.type === 'io' ? 160 : 140;
    const h = n.type === 'decision' ? 110 : 50;
    g.setNode(n.id, { width: w, height: h });
  }

  // Set edges
  for (const e of flowEdges) {
    g.setEdge(e.source, e.target);
  }

  dagre.layout(g);

  const layoutedNodes: Node[] = flowNodes.map((n) => {
    const pos = g.node(n.id);
    const w = n.type === 'decision' ? 140 : n.type === 'io' ? 160 : 140;
    const h = n.type === 'decision' ? 110 : 50;
    return {
      id: n.id,
      type: 'custom',
      position: {
        x: (pos?.x ?? 0) - w / 2,
        y: (pos?.y ?? 0) - h / 2,
      },
      data: { label: n.label, nodeType: n.type },
    };
  });

  const layoutedEdges: Edge[] = flowEdges.map((e: FlowchartEdge) => {
    const isLoop = e.label === 'loop';
    const isDecision = e.label === 'Y' || e.label === 'N';
    const hasLabel = !!e.label;

    return {
      id: e.id,
      source: e.source,
      target: e.target,
      label: e.label || undefined,
      type: 'smoothstep' as const,
      animated: isLoop,
      style: {
        stroke: isLoop ? '#f59e0b' : '#94a3b8',
        strokeWidth: isLoop ? 2 : 1.5,
        strokeDasharray: isLoop ? '6 3' : undefined,
      },
      labelStyle: {
        fontSize: isDecision ? 13 : 11,
        fill: isDecision ? '#1e293b' : '#64748b',
        fontWeight: isDecision ? 700 : 500,
      },
      labelBgStyle: {
        fill: isDecision ? '#f8fafc' : '#fff',
        fillOpacity: 0.95,
        stroke: isDecision ? '#94a3b8' : 'transparent',
        strokeWidth: isDecision ? 1 : 0,
      },
      labelBgPadding: [5, 3] as [number, number],
      labelBgBorderRadius: 4,
    };
  });

  return { nodes: layoutedNodes, edges: layoutedEdges };
}

// --- Main component ---
interface FlowchartViewProps {
  data: FlowchartData | null;
  loading: boolean;
  error: string | null;
}

export default function FlowchartView({ data, loading, error }: FlowchartViewProps) {
  const reactFlowRef = useRef<HTMLDivElement>(null);

  const initialData = useMemo(() => {
    if (!data || !data.nodes || !data.nodes.length) {
      return { nodes: [] as Node[], edges: [] as Edge[] };
    }
    try {
      return dagreLayout(data.nodes, data.edges);
    } catch {
      return { nodes: [] as Node[], edges: [] as Edge[] };
    }
  }, [data]);

  const [nodes, setNodes, onNodesChange] = useNodesState<Node>(initialData.nodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>(initialData.edges);

  useEffect(() => {
    if (initialData.nodes && initialData.nodes.length > 0) {
      setNodes(initialData.nodes);
      setEdges(initialData.edges);
    }
  }, [initialData, setNodes, setEdges]);

  // Export
  const doExport = useCallback((format: 'png' | 'svg') => {
    const el = reactFlowRef.current?.querySelector('.react-flow__viewport') as HTMLElement;
    if (!el) return;
    const fn = format === 'png' ? toPng : toSvg;
    fn(el, { backgroundColor: '#ffffff', pixelRatio: 2 }).then((dataUrl: string) => {
      const a = document.createElement('a');
      a.href = dataUrl;
      a.download = `flowchart.${format}`;
      a.click();
    });
  }, []);

  const fillStyle: React.CSSProperties = {
    position: 'absolute',
    top: 0, left: 0, right: 0, bottom: 0,
  };

  if (loading) {
    return (
      <div className="flowchart-placeholder" style={fillStyle}>
        <div className="loading-spinner" />
        <p>Parsing code...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flowchart-placeholder error" style={fillStyle}>
        <p className="error-icon">⚠️</p>
        <p className="error-text">{error}</p>
      </div>
    );
  }

  if (data && data.nodes.length > 0) {
    return (
      <div ref={reactFlowRef} style={{ ...fillStyle, background: '#fff' }}>
        <div style={{
          position: 'absolute', top: 8, left: 12, zIndex: 10,
          fontSize: 11, color: '#94a3b8',
          background: 'rgba(255,255,255,0.9)', padding: '2px 8px', borderRadius: 4,
        }}>
          {data.nodes.length} nodes · {data.edges.length} edges
        </div>

        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          nodeTypes={nodeTypes}
          fitView
          fitViewOptions={{ padding: 0.3, maxZoom: 1.5 }}
          defaultViewport={{ x: 0, y: 0, zoom: 1 }}
          style={{ background: '#fafafa' }}
        >
          <Controls />
          <Background color="#e2e8f0" gap={20} />
          <MiniMap
            nodeColor={(n) => {
              const t = (n.data as { nodeType?: string })?.nodeType;
              return SHAPE_COLORS[t || 'process'] || '#3b82f6';
            }}
          />
        </ReactFlow>

        <div style={{ position: 'absolute', top: 8, right: 12, display: 'flex', gap: 6, zIndex: 10 }}>
          <button onClick={() => doExport('png')}
            style={{ padding: '5px 10px', border: '1px solid #e2e8f0', background: '#fff', borderRadius: 6, cursor: 'pointer', fontSize: 11 }}
          >🖼️ PNG</button>
          <button onClick={() => doExport('svg')}
            style={{ padding: '5px 10px', border: '1px solid #e2e8f0', background: '#fff', borderRadius: 6, cursor: 'pointer', fontSize: 11 }}
          >📐 SVG</button>
        </div>
      </div>
    );
  }

  return (
    <div className="flowchart-placeholder" style={fillStyle}>
      <p className="placeholder-icon">📊</p>
      <p className="placeholder-title">Flowchart Preview</p>
      <p className="placeholder-hint">
        Write code, select language, click <strong>Generate</strong>
      </p>
    </div>
  );
}
