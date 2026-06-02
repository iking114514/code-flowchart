export type NodeType = 'start' | 'end' | 'process' | 'decision' | 'io';

export interface FlowchartNode {
  id: string;
  type: NodeType;
  label: string;
}

export interface FlowchartEdge {
  id: string;
  source: string;
  target: string;
  label?: string | null;
}

export interface FlowchartData {
  nodes: FlowchartNode[];
  edges: FlowchartEdge[];
}

export interface ParseResponse {
  success: boolean;
  flowchart?: FlowchartData;
  error?: string | null;
}

export type Language = 'python' | 'c' | 'cpp' | 'java';

export const LANGUAGE_LABELS: Record<Language, string> = {
  python: 'Python',
  c: 'C',
  cpp: 'C++',
  java: 'Java',
};

export const SAMPLE_CODE: Record<Language, string> = {
  python: `def fibonacci(n):
    if n <= 1:
        return n
    a, b = 0, 1
    for i in range(2, n + 1):
        a, b = b, a + b
    return b`,
  c: `int factorial(int n) {
    if (n <= 1) {
        return 1;
    }
    int result = 1;
    for (int i = 2; i <= n; i++) {
        result *= i;
    }
    return result;
}`,
  cpp: `int main() {
    int x = 10;
    if (x > 5) {
        std::cout << "Large" << std::endl;
    } else {
        std::cout << "Small" << std::endl;
    }
    return 0;
}`,
  java: `public static void main(String[] args) {
    int x = 10;
    while (x > 0) {
        System.out.println(x);
        x--;
    }
    System.out.println("Done!");
}`,
};
