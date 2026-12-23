{{/*
Labels from the Kubernetes recommended set, so kubectl, dashboards and the test framework can select
resources the same way. "selectorLabels" must never change after the first install: a Deployment's
selector is immutable.
*/}}

{{- define "qa-stack.chart" -}}
{{ .Chart.Name }}-{{ .Chart.Version | replace "+" "_" }}
{{- end }}

{{- define "qa-stack.commonLabels" -}}
helm.sh/chart: {{ include "qa-stack.chart" . }}
app.kubernetes.io/part-of: qa-stack
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{- define "qa-stack.juiceShop.selectorLabels" -}}
app.kubernetes.io/name: juice-shop
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{- define "qa-stack.juiceShop.labels" -}}
{{ include "qa-stack.commonLabels" . }}
app.kubernetes.io/name: juice-shop
app.kubernetes.io/component: app-under-test
app.kubernetes.io/version: {{ .Values.juiceShop.image.tag | quote }}
{{- end }}

{{- define "qa-stack.testRunner.labels" -}}
{{ include "qa-stack.commonLabels" . }}
app.kubernetes.io/name: qa-runner
app.kubernetes.io/component: test-runner
app.kubernetes.io/version: {{ .Values.testRunner.image.tag | quote }}
{{- end }}
