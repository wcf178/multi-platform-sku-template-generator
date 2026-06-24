<template>
  <div id="app">
    <el-container>
      <el-header class="header">
        <div>
          <h2>多平台 SKU 导入模板生成器</h2>
          <p>配置驱动 + 字段解析器 + 平台策略 + 配置管理页面</p>
        </div>
      </el-header>

      <el-main>
        <el-tabs v-model="activeTab" type="border-card">
          <el-tab-pane label="生成演示" name="demo">
            <el-row :gutter="20">
              <el-col :span="8">
                <el-card shadow="hover">
                  <div slot="header">演示流程</div>
                  <el-steps direction="vertical" :active="4">
                    <el-step title="读取 SKU 数据" description="使用脱敏 Hard SKU 示例数据"></el-step>
                    <el-step title="选择平台" description="平台模板来自数据库配置"></el-step>
                    <el-step title="解析字段" description="direct/static/mapping/custom"></el-step>
                    <el-step title="生成文件" description="输出 CSV 并打包 ZIP"></el-step>
                  </el-steps>
                </el-card>

                <el-card class="mt20" shadow="hover">
                  <div slot="header">平台选择</div>
                  <el-checkbox-group v-model="selectedPlatforms">
                    <el-checkbox
                      v-for="platform in platforms"
                      :key="platform.platform_code"
                      :label="platform.platform_code"
                    >
                      {{ platform.platform_code }} - {{ platform.name }}
                    </el-checkbox>
                  </el-checkbox-group>
                  <el-button
                    type="primary"
                    class="mt20"
                    :loading="generating"
                    @click="handleGenerate"
                  >
                    生成模板
                  </el-button>
                </el-card>
              </el-col>

              <el-col :span="16">
                <el-card shadow="hover">
                  <div slot="header">
                    <span>产品中心 SKU 源数据预览</span>
                    <span class="header-tip">共展示 {{ skuColumns.length }} 个源字段</span>
                  </div>
                  <el-table :data="skus" border size="small" height="360">
                    <el-table-column
                      v-for="column in skuColumns"
                      :key="column.prop"
                      :prop="column.prop"
                      :label="column.label"
                      :width="column.width"
                      :min-width="column.minWidth"
                      show-overflow-tooltip
                    >
                      <template slot-scope="scope">
                        {{ formatSkuValue(scope.row[column.prop]) }}
                      </template>
                    </el-table-column>
                  </el-table>
                </el-card>

                <el-card class="mt20" shadow="hover">
                  <div slot="header">生成结果</div>
                  <el-empty v-if="!result" description="暂无生成结果"></el-empty>
                  <div v-else>
                    <el-alert
                      type="success"
                      :closable="false"
                      :title="`任务号：${result.job_no}`"
                    ></el-alert>

                    <div class="mt20" v-if="result.zip_file">
                      <el-button type="success" size="small">
                        <a :href="downloadUrl(result.zip_file.download_path)" target="_blank">
                          下载 ZIP：{{ result.zip_file.file_name }}
                        </a>
                      </el-button>
                    </div>

                    <el-table class="mt20" :data="result.files" border size="small">
                      <el-table-column prop="platform" label="平台" width="100"></el-table-column>
                      <el-table-column prop="file_name" label="文件名"></el-table-column>
                      <el-table-column label="下载" width="100">
                        <template slot-scope="scope">
                          <a :href="downloadUrl(scope.row.download_path)" target="_blank">下载</a>
                        </template>
                      </el-table-column>
                    </el-table>

                    <el-table
                      v-if="result.failures && result.failures.length"
                      class="mt20"
                      :data="result.failures"
                      border
                      size="small"
                    >
                      <el-table-column prop="platform" label="失败平台" width="120"></el-table-column>
                      <el-table-column prop="error" label="失败原因"></el-table-column>
                    </el-table>
                  </div>
                </el-card>

                <el-card class="mt20" shadow="hover">
                  <div slot="header">任务记录</div>
                  <el-table :data="jobs" border size="small" height="220">
                    <el-table-column prop="job_no" label="任务号" width="240"></el-table-column>
                    <el-table-column prop="platforms" label="平台" width="130"></el-table-column>
                    <el-table-column prop="sku_count" label="SKU数" width="80"></el-table-column>
                    <el-table-column prop="success_count" label="成功" width="80"></el-table-column>
                    <el-table-column prop="fail_count" label="失败" width="80"></el-table-column>
                    <el-table-column prop="created_at" label="创建时间" width="170"></el-table-column>
                  </el-table>
                </el-card>
              </el-col>
            </el-row>
          </el-tab-pane>

          <el-tab-pane label="模板配置" name="template">
            <el-card shadow="hover">
              <div slot="header">
                <span>模板配置</span>
                <el-button type="primary" size="small" class="float-right" @click="openTemplateDialog()">
                  添加模板
                </el-button>
              </div>

              <el-form :inline="true" :model="templateSearch" size="small">
                <el-form-item label="平台">
                  <el-select v-model="templateSearch.platform_code" clearable placeholder="请选择平台">
                    <el-option
                      v-for="(name, code) in options.platforms"
                      :key="code"
                      :label="`${code} - ${name}`"
                      :value="code"
                    ></el-option>
                  </el-select>
                </el-form-item>
                <el-form-item label="模板名称">
                  <el-input v-model="templateSearch.name" clearable placeholder="请输入模板名称"></el-input>
                </el-form-item>
                <el-form-item label="状态">
                  <el-select v-model="templateSearch.status" clearable placeholder="请选择状态">
                    <el-option label="启用" value="1"></el-option>
                    <el-option label="禁用" value="0"></el-option>
                  </el-select>
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="loadTemplates">搜索</el-button>
                  <el-button @click="resetTemplateSearch">重置</el-button>
                </el-form-item>
              </el-form>

              <el-table :data="templates" border size="small">
                <el-table-column prop="platform_name" label="平台" width="120"></el-table-column>
                <el-table-column prop="name" label="模板名称"></el-table-column>
                <el-table-column prop="version" label="版本" width="100"></el-table-column>
                <el-table-column prop="status_text" label="状态" width="90"></el-table-column>
                <el-table-column prop="created_at" label="创建时间" width="130"></el-table-column>
                <el-table-column prop="updated_at" label="更新时间" width="130"></el-table-column>
                <el-table-column label="操作" width="260" fixed="right">
                  <template slot-scope="scope">
                    <el-button size="mini" type="primary" @click="openFieldDialog(scope.row)">编辑字段</el-button>
                    <el-button size="mini" @click="openTemplateDialog(scope.row)">修改</el-button>
                    <el-button size="mini" type="danger" @click="handleDeleteTemplate(scope.row)">删除</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </el-card>
          </el-tab-pane>

          <el-tab-pane label="字段映射配置" name="mapping">
            <el-card shadow="hover">
              <div slot="header">
                <span>字段映射配置</span>
                <el-button type="primary" size="small" class="float-right" @click="openMappingDialog()">
                  添加映射
                </el-button>
                <el-button
                  type="danger"
                  size="small"
                  class="float-right mr10"
                  :disabled="!selectedMappingIds.length"
                  @click="handleBatchDeleteMappings"
                >
                  批量删除
                </el-button>
              </div>

              <el-form :inline="true" :model="mappingSearch" size="small">
                <el-form-item label="平台">
                  <el-select v-model="mappingSearch.platfom_code" clearable placeholder="请选择平台">
                    <el-option
                      v-for="(name, code) in options.platforms"
                      :key="code"
                      :label="`${code} - ${name}`"
                      :value="code"
                    ></el-option>
                  </el-select>
                </el-form-item>
                <el-form-item label="映射类型">
                  <el-select v-model="mappingSearch.mapping_field" clearable placeholder="请选择映射类型">
                    <el-option
                      v-for="(name, code) in options.mapping_fields"
                      :key="code"
                      :label="name"
                      :value="code"
                    ></el-option>
                  </el-select>
                </el-form-item>
                <el-form-item label="产品中心值">
                  <el-input v-model="mappingSearch.origin_value" clearable placeholder="请输入产品中心值"></el-input>
                </el-form-item>
                <el-form-item label="三方仓值">
                  <el-input v-model="mappingSearch.mapped_value" clearable placeholder="请输入三方仓值"></el-input>
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="loadMappings">搜索</el-button>
                  <el-button @click="resetMappingSearch">重置</el-button>
                </el-form-item>
              </el-form>

              <el-table
                :data="mappings"
                border
                size="small"
                @selection-change="handleMappingSelection"
              >
                <el-table-column type="selection" width="45"></el-table-column>
                <el-table-column prop="mapping_code" label="映射代码" width="150"></el-table-column>
                <el-table-column prop="platform_name" label="平台" width="100"></el-table-column>
                <el-table-column prop="mapping_field_name" label="映射类型" width="120"></el-table-column>
                <el-table-column prop="origin_value" label="产品中心值"></el-table-column>
                <el-table-column prop="mapped_value" label="三方仓值"></el-table-column>
                <el-table-column prop="note" label="备注"></el-table-column>
                <el-table-column label="操作" width="160" fixed="right">
                  <template slot-scope="scope">
                    <el-button size="mini" @click="openMappingDialog(scope.row)">修改</el-button>
                    <el-button size="mini" type="danger" @click="handleDeleteMapping(scope.row)">删除</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </el-card>
          </el-tab-pane>
        </el-tabs>
      </el-main>
    </el-container>

    <el-dialog :title="templateForm.id ? '修改模板' : '添加模板'" :visible.sync="templateDialogVisible" width="520px">
      <el-form :model="templateForm" label-width="90px">
        <el-form-item label="平台">
          <el-select v-model="templateForm.platform_code" placeholder="请选择平台" class="full-width">
            <el-option
              v-for="(name, code) in options.platforms"
              :key="code"
              :label="`${code} - ${name}`"
              :value="code"
            ></el-option>
          </el-select>
        </el-form-item>
        <el-form-item label="模板名称">
          <el-input v-model="templateForm.name" placeholder="请输入模板名称"></el-input>
        </el-form-item>
        <el-form-item label="版本">
          <el-input v-model="templateForm.version" placeholder="如 v1.0"></el-input>
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="templateForm.status">
            <el-radio :label="1">启用</el-radio>
            <el-radio :label="0">禁用</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <span slot="footer">
        <el-button @click="templateDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSaveTemplate">保存</el-button>
      </span>
    </el-dialog>

    <el-dialog :title="fieldDialogTitle" :visible.sync="fieldDialogVisible" width="1120px">
      <el-alert
        title="字段配置会决定 CSV 的列顺序、列名和取值方式。mapping 类型的 parse_key 通常为 category_YT 这类映射命名空间。"
        type="info"
        :closable="false"
        class="mb15"
      ></el-alert>
      <el-button type="primary" size="small" @click="addFieldRow">添加字段</el-button>
      <el-table :data="fieldRows" border size="small" class="mt20">
        <el-table-column label="排序" width="80">
          <template slot-scope="scope">
            <el-input-number v-model="scope.row.field_order" :min="1" size="mini" controls-position="right"></el-input-number>
          </template>
        </el-table-column>
        <el-table-column label="字段标识" width="150">
          <template slot-scope="scope">
            <el-input v-model="scope.row.field_code" size="mini"></el-input>
          </template>
        </el-table-column>
        <el-table-column label="导出列名" width="170">
          <template slot-scope="scope">
            <el-input v-model="scope.row.field_label" size="mini"></el-input>
          </template>
        </el-table-column>
        <el-table-column label="解析类型" width="150">
          <template slot-scope="scope">
            <el-select v-model="scope.row.parse_type" size="mini">
              <el-option
                v-for="(name, code) in options.parse_types"
                :key="code"
                :label="name"
                :value="code"
              ></el-option>
            </el-select>
          </template>
        </el-table-column>
        <el-table-column label="解析Key" width="180">
          <template slot-scope="scope">
            <el-input v-model="scope.row.parse_key" size="mini"></el-input>
          </template>
        </el-table-column>
        <el-table-column label="必须" width="90">
          <template slot-scope="scope">
            <el-switch v-model="scope.row.is_required" :active-value="1" :inactive-value="0"></el-switch>
          </template>
        </el-table-column>
        <el-table-column label="默认值" width="160">
          <template slot-scope="scope">
            <el-input v-model="scope.row.default_value" size="mini"></el-input>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="80">
          <template slot-scope="scope">
            <el-button type="text" class="danger-text" @click="fieldRows.splice(scope.$index, 1)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <span slot="footer">
        <el-button @click="fieldDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSaveFields">保存所有</el-button>
      </span>
    </el-dialog>

    <el-dialog :title="mappingForm.id ? '修改映射' : '添加映射'" :visible.sync="mappingDialogVisible" width="560px">
      <el-form :model="mappingForm" label-width="100px">
        <el-form-item label="映射代码">
          <el-input :value="generatedMappingCode" readonly></el-input>
        </el-form-item>
        <el-form-item label="映射类型">
          <el-select v-model="mappingForm.mapping_field" placeholder="请选择映射类型" class="full-width">
            <el-option
              v-for="(name, code) in options.mapping_fields"
              :key="code"
              :label="name"
              :value="code"
            ></el-option>
          </el-select>
        </el-form-item>
        <el-form-item label="平台">
          <el-select v-model="mappingForm.platfom_code" placeholder="请选择平台" class="full-width">
            <el-option
              v-for="(name, code) in options.platforms"
              :key="code"
              :label="`${code} - ${name}`"
              :value="code"
            ></el-option>
          </el-select>
        </el-form-item>
        <el-form-item label="产品中心值">
          <el-input v-model="mappingForm.origin_value" placeholder="请输入产品中心值"></el-input>
        </el-form-item>
        <el-form-item label="三方仓值">
          <el-input v-model="mappingForm.mapped_value" placeholder="请输入三方仓值"></el-input>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="mappingForm.note" type="textarea" placeholder="请输入备注"></el-input>
        </el-form-item>
      </el-form>
      <span slot="footer">
        <el-button @click="mappingDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSaveMapping">保存</el-button>
      </span>
    </el-dialog>
  </div>
</template>

<script>
import {
  batchDeleteMappings,
  deleteMapping,
  deleteTemplate,
  downloadUrl,
  fetchConfigOptions,
  fetchJobs,
  fetchMappings,
  fetchPlatforms,
  fetchSkus,
  fetchTemplateFields,
  fetchTemplates,
  generateTemplates,
  saveMapping,
  saveTemplate,
  saveTemplateFields,
} from './api/client';

function emptyTemplateForm() {
  return {
    id: 0,
    platform_code: '',
    name: '',
    version: 'v1.0',
    status: 1,
  };
}

function emptyMappingForm() {
  return {
    id: 0,
    mapping_code: '',
    platfom_code: '',
    mapping_field: '',
    origin_value: '',
    mapped_value: '',
    note: '',
  };
}

export default {
  name: 'App',
  data() {
    return {
      activeTab: 'demo',
      options: {
        platforms: {},
        parse_types: {},
        mapping_fields: {},
      },
      platforms: [],
      selectedPlatforms: [],
      skus: [],
      skuColumns: [
        { prop: 'sku', label: 'SKU', width: 190 },
        { prop: 'spu', label: 'SPU', width: 130 },
        { prop: 'goodsName', label: '商品名称', minWidth: 260 },
        { prop: 'goodsWidth', label: '宽(cm)', width: 90 },
        { prop: 'goodsHeight', label: '高(cm)', width: 90 },
        { prop: 'goodsLength', label: '长(cm)', width: 90 },
        { prop: 'goodsWeight', label: '重量(kg)', width: 100 },
        { prop: 'goodsCost', label: '成本', width: 90 },
        { prop: 'isFitting', label: '是否配件', width: 90 },
        { prop: 'brandName', label: '品牌', width: 120 },
        { prop: 'specialProperty', label: '特殊属性', width: 130 },
        { prop: 'productLineName', label: '产品线', width: 120 },
        { prop: 'hsName', label: '中文品名', minWidth: 180 },
        { prop: 'hsNameEn', label: '英文品名', minWidth: 220 },
        { prop: 'hsMaterial', label: '材质', minWidth: 160 },
        { prop: 'packageNum', label: '包装数量', width: 100 },
        { prop: 'useTo', label: '用途', minWidth: 180 },
        { prop: 'mainMuliSkuArr', label: '父料号成本', minWidth: 220 },
        { prop: 'secMuliSkuArr', label: '子料号列表', minWidth: 160 },
      ],
      jobs: [],
      result: null,
      generating: false,

      templateSearch: {
        platform_code: '',
        name: '',
        status: '',
      },
      templates: [],
      templateDialogVisible: false,
      templateForm: emptyTemplateForm(),
      fieldDialogVisible: false,
      currentTemplate: null,
      fieldRows: [],

      mappingSearch: {
        platfom_code: '',
        mapping_field: '',
        origin_value: '',
        mapped_value: '',
      },
      mappings: [],
      selectedMappingIds: [],
      mappingDialogVisible: false,
      mappingForm: emptyMappingForm(),
    };
  },
  computed: {
    fieldDialogTitle() {
      return this.currentTemplate ? `字段配置：${this.currentTemplate.name}` : '字段配置';
    },
    generatedMappingCode() {
      if (!this.mappingForm.mapping_field || !this.mappingForm.platfom_code) {
        return '';
      }
      return `${this.mappingForm.mapping_field}_${this.mappingForm.platfom_code}`;
    },
  },
  mounted() {
    this.loadData();
  },
  methods: {
    downloadUrl,
    formatSkuValue(value) {
      if (Array.isArray(value)) {
        return value.length ? value.join('、') : '-';
      }
      if (value && typeof value === 'object') {
        const entries = Object.entries(value);
        return entries.length ? entries.map(([key, val]) => `${key}: ${val}`).join('；') : '-';
      }
      return value === '' || value === null || value === undefined ? '-' : value;
    },
    async loadData() {
      const [optionRes, platformRes, skuRes, jobRes] = await Promise.all([
        fetchConfigOptions(),
        fetchPlatforms(),
        fetchSkus(),
        fetchJobs(),
      ]);
      this.options = optionRes.data.data;
      this.platforms = platformRes.data.data;
      this.selectedPlatforms = this.platforms.map(item => item.platform_code);
      this.skus = skuRes.data.data;
      this.jobs = jobRes.data.data;
      await Promise.all([this.loadTemplates(), this.loadMappings()]);
    },
    async handleGenerate() {
      if (!this.selectedPlatforms.length) {
        this.$message.warning('请至少选择一个平台');
        return;
      }
      this.generating = true;
      try {
        const res = await generateTemplates(this.selectedPlatforms);
        this.result = res.data.data;
        await this.refreshJobs();
        this.$message.success('模板生成完成');
      } catch (error) {
        this.$message.error(error.response?.data?.detail || '模板生成失败');
      } finally {
        this.generating = false;
      }
    },
    async refreshJobs() {
      const jobRes = await fetchJobs();
      this.jobs = jobRes.data.data;
    },
    async loadTemplates() {
      const res = await fetchTemplates(this.templateSearch);
      this.templates = res.data.data;
    },
    resetTemplateSearch() {
      this.templateSearch = {
        platform_code: '',
        name: '',
        status: '',
      };
      this.loadTemplates();
    },
    openTemplateDialog(row) {
      this.templateForm = row ? { ...row } : emptyTemplateForm();
      this.templateDialogVisible = true;
    },
    async handleSaveTemplate() {
      if (!this.templateForm.platform_code || !this.templateForm.name) {
        this.$message.warning('平台和模板名称不能为空');
        return;
      }
      await saveTemplate(this.templateForm);
      this.templateDialogVisible = false;
      await Promise.all([this.loadTemplates(), this.loadData()]);
      this.$message.success('模板保存成功');
    },
    async handleDeleteTemplate(row) {
      await this.$confirm(`确认删除模板 ${row.name}？`, '提示', { type: 'warning' });
      await deleteTemplate(row.id);
      await this.loadTemplates();
      this.$message.success('模板已删除');
    },
    async openFieldDialog(row) {
      this.currentTemplate = row;
      const res = await fetchTemplateFields(row.id);
      this.fieldRows = res.data.data;
      this.fieldDialogVisible = true;
    },
    addFieldRow() {
      this.fieldRows.push({
        field_order: this.fieldRows.length + 1,
        field_code: '',
        field_label: '',
        parse_type: 'direct',
        parse_key: '',
        is_required: 0,
        default_value: '',
      });
    },
    async handleSaveFields() {
      if (!this.currentTemplate) {
        return;
      }
      const invalid = this.fieldRows.some(row => !row.field_code || !row.field_label || !row.parse_type);
      if (invalid) {
        this.$message.warning('字段标识、导出列名和解析类型不能为空');
        return;
      }
      await saveTemplateFields(this.currentTemplate.id, this.fieldRows);
      this.fieldDialogVisible = false;
      this.$message.success('字段配置已保存');
    },
    async loadMappings() {
      const res = await fetchMappings(this.mappingSearch);
      this.mappings = res.data.data;
    },
    resetMappingSearch() {
      this.mappingSearch = {
        platfom_code: '',
        mapping_field: '',
        origin_value: '',
        mapped_value: '',
      };
      this.loadMappings();
    },
    openMappingDialog(row) {
      this.mappingForm = row ? { ...row } : emptyMappingForm();
      this.mappingDialogVisible = true;
    },
    async handleSaveMapping() {
      if (
        !this.mappingForm.mapping_field ||
        !this.mappingForm.platfom_code ||
        !this.mappingForm.origin_value ||
        !this.mappingForm.mapped_value
      ) {
        this.$message.warning('映射类型、平台、产品中心值和三方仓值不能为空');
        return;
      }
      await saveMapping({
        ...this.mappingForm,
        mapping_code: this.generatedMappingCode,
      });
      this.mappingDialogVisible = false;
      await this.loadMappings();
      this.$message.success('映射保存成功');
    },
    async handleDeleteMapping(row) {
      await this.$confirm(`确认删除映射 ${row.mapping_code}？`, '提示', { type: 'warning' });
      await deleteMapping(row.id);
      await this.loadMappings();
      this.$message.success('映射已删除');
    },
    handleMappingSelection(rows) {
      this.selectedMappingIds = rows.map(row => row.id);
    },
    async handleBatchDeleteMappings() {
      await this.$confirm(`确认删除选中的 ${this.selectedMappingIds.length} 条映射？`, '提示', {
        type: 'warning',
      });
      await batchDeleteMappings(this.selectedMappingIds);
      this.selectedMappingIds = [];
      await this.loadMappings();
      this.$message.success('映射已批量删除');
    },
  },
};
</script>

<style>
body {
  margin: 0;
  background: #f5f7fa;
}

a {
  color: inherit;
  text-decoration: none;
}

.header {
  height: 86px !important;
  padding: 14px 28px;
  color: #fff;
  background: #1f2d3d;
}

.header h2 {
  margin: 0 0 8px;
}

.header p {
  margin: 0;
  color: #d3dce6;
}

.mt20 {
  margin-top: 20px;
}

.mb15 {
  margin-bottom: 15px;
}

.mr10 {
  margin-right: 10px;
}

.float-right {
  float: right;
}

.full-width {
  width: 100%;
}

.danger-text {
  color: #f56c6c;
}

.header-tip {
  margin-left: 12px;
  color: #909399;
  font-size: 13px;
}
</style>
